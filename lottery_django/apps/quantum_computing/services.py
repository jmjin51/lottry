"""
量子计算服务层
提供量子计算相关的业务逻辑
"""
import logging
import uuid
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from decimal import Decimal
import json

from django.db import transaction
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model

from qiskit import QuantumCircuit, transpile, Aer
from qiskit.quantum_info import Statevector, DensityMatrix
from qiskit.algorithms import QAOA, VQE
from qiskit.algorithms.optimizers import COBYLA, SPSA
from qiskit.opflow import PauliSumOp
from qiskit.circuit.library import TwoLocal, EfficientSU2
from qiskit.primitives import Sampler, Estimator
from qiskit_aer import AerSimulator

from .models import (
    QuantumProcessor, QuantumAlgorithm, QuantumCircuit as QuantumCircuitModel,
    QuantumJob, QuantumGate, QuantumState, QuantumError, QuantumMetric, QuantumLog
)

User = get_user_model()
logger = logging.getLogger(__name__)


class QuantumComputingService:
    """量子计算服务"""
    
    def __init__(self):
        self.simulator = AerSimulator()
        self.sampler = Sampler()
        self.estimator = Estimator()
    
    def create_quantum_processor(self, user: User, processor_data: Dict[str, Any]) -> QuantumProcessor:
        """创建量子处理器"""
        try:
            with transaction.atomic():
                processor = QuantumProcessor.objects.create(
                    created_by=user,
                    **processor_data
                )
                
                # 记录日志
                self._log_processor_event(processor, 'created', f"处理器 {processor.name} 创建成功")
                
                return processor
        except Exception as e:
            logger.error(f"创建量子处理器失败: {e}")
            raise ValidationError(f"创建量子处理器失败: {e}")
    
    def create_quantum_algorithm(self, user: User, algorithm_data: Dict[str, Any]) -> QuantumAlgorithm:
        """创建量子算法"""
        try:
            with transaction.atomic():
                algorithm = QuantumAlgorithm.objects.create(
                    created_by=user,
                    **algorithm_data
                )
                
                # 记录日志
                self._log_algorithm_event(algorithm, 'created', f"算法 {algorithm.name} 创建成功")
                
                return algorithm
        except Exception as e:
            logger.error(f"创建量子算法失败: {e}")
            raise ValidationError(f"创建量子算法失败: {e}")
    
    def create_quantum_circuit(self, algorithm: QuantumAlgorithm, processor: QuantumProcessor, 
                              circuit_data: Dict[str, Any]) -> QuantumCircuitModel:
        """创建量子电路"""
        try:
            with transaction.atomic():
                circuit = QuantumCircuitModel.objects.create(
                    algorithm=algorithm,
                    processor=processor,
                    **circuit_data
                )
                
                # 记录日志
                self._log_circuit_event(circuit, 'created', f"电路 {circuit.name} 创建成功")
                
                return circuit
        except Exception as e:
            logger.error(f"创建量子电路失败: {e}")
            raise ValidationError(f"创建量子电路失败: {e}")
    
    def submit_quantum_job(self, user: User, circuit: QuantumCircuitModel, 
                          job_data: Dict[str, Any]) -> QuantumJob:
        """提交量子任务"""
        try:
            with transaction.atomic():
                job = QuantumJob.objects.create(
                    created_by=user,
                    circuit=circuit,
                    processor=circuit.processor,
                    **job_data
                )
                
                # 更新电路状态
                circuit.status = 'running'
                circuit.save()
                
                # 记录日志
                self._log_job_event(job, 'submitted', f"任务 {job.name} 提交成功")
                
                return job
        except Exception as e:
            logger.error(f"提交量子任务失败: {e}")
            raise ValidationError(f"提交量子任务失败: {e}")
    
    def execute_quantum_job(self, job: QuantumJob) -> Dict[str, Any]:
        """执行量子任务"""
        try:
            # 更新任务状态
            job.status = 'running'
            job.started_at = timezone.now()
            job.save()
            
            # 构建量子电路
            qc = self._build_quantum_circuit(job.circuit)
            
            # 执行量子电路
            start_time = timezone.now()
            result = self.simulator.run(qc, shots=job.shots).result()
            execution_time = (timezone.now() - start_time).total_seconds()
            
            # 处理结果
            counts = result.get_counts()
            measurements = list(counts.keys())
            
            # 更新任务结果
            job.result = {
                'counts': counts,
                'measurements': measurements,
                'execution_time': execution_time
            }
            job.measurements = measurements
            job.execution_time = execution_time
            job.status = 'completed'
            job.completed_at = timezone.now()
            job.save()
            
            # 创建量子状态记录
            self._create_quantum_states(job, counts)
            
            # 记录日志
            self._log_job_event(job, 'completed', f"任务 {job.name} 执行完成")
            
            return {
                'job_id': str(job.id),
                'status': 'completed',
                'result': job.result,
                'execution_time': execution_time
            }
            
        except Exception as e:
            # 记录错误
            job.status = 'failed'
            job.save()
            
            self._create_quantum_error(job.processor, 'software_error', 
                                    f"任务执行失败: {str(e)}", 'high', job)
            
            logger.error(f"执行量子任务失败: {e}")
            raise ValidationError(f"执行量子任务失败: {e}")
    
    def optimize_quantum_circuit(self, circuit: QuantumCircuitModel) -> QuantumCircuitModel:
        """优化量子电路"""
        try:
            # 构建原始电路
            qc = self._build_quantum_circuit(circuit)
            
            # 优化电路
            optimized_qc = transpile(qc, optimization_level=3)
            
            # 更新电路数据
            circuit.circuit_data = {
                'gates': self._extract_gates(optimized_qc),
                'depth': optimized_qc.depth(),
                'gate_count': len(optimized_qc.data)
            }
            circuit.gates = self._extract_gates(optimized_qc)
            circuit.depth = optimized_qc.depth()
            circuit.status = 'optimized'
            circuit.save()
            
            # 记录日志
            self._log_circuit_event(circuit, 'optimized', f"电路 {circuit.name} 优化完成")
            
            return circuit
            
        except Exception as e:
            logger.error(f"优化量子电路失败: {e}")
            raise ValidationError(f"优化量子电路失败: {e}")
    
    def run_quantum_algorithm(self, algorithm: QuantumAlgorithm, 
                             processor: QuantumProcessor, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """运行量子算法"""
        try:
            if algorithm.algorithm_type == 'optimization':
                return self._run_optimization_algorithm(algorithm, processor, parameters)
            elif algorithm.algorithm_type == 'simulation':
                return self._run_simulation_algorithm(algorithm, processor, parameters)
            elif algorithm.algorithm_type == 'machine_learning':
                return self._run_ml_algorithm(algorithm, processor, parameters)
            else:
                raise ValidationError(f"不支持的算法类型: {algorithm.algorithm_type}")
                
        except Exception as e:
            logger.error(f"运行量子算法失败: {e}")
            raise ValidationError(f"运行量子算法失败: {e}")
    
    def _run_optimization_algorithm(self, algorithm: QuantumAlgorithm, 
                                   processor: QuantumProcessor, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """运行优化算法"""
        try:
            # 创建QAOA算法实例
            qaoa = QAOA(optimizer=COBYLA(), reps=parameters.get('reps', 2))
            
            # 构建问题哈密顿量
            problem = self._build_problem_hamiltonian(parameters)
            
            # 运行算法
            result = qaoa.compute_minimum_eigenvalue(problem)
            
            return {
                'algorithm_type': 'optimization',
                'result': result,
                'optimal_value': result.eigenvalue,
                'optimal_parameters': result.optimal_parameters
            }
            
        except Exception as e:
            logger.error(f"运行优化算法失败: {e}")
            raise ValidationError(f"运行优化算法失败: {e}")
    
    def _run_simulation_algorithm(self, algorithm: QuantumAlgorithm, 
                                 processor: QuantumProcessor, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """运行模拟算法"""
        try:
            # 构建量子电路
            qc = self._build_simulation_circuit(parameters)
            
            # 执行模拟
            result = self.simulator.run(qc, shots=parameters.get('shots', 1000)).result()
            
            return {
                'algorithm_type': 'simulation',
                'result': result.get_counts(),
                'state_vector': result.get_statevector().data.tolist()
            }
            
        except Exception as e:
            logger.error(f"运行模拟算法失败: {e}")
            raise ValidationError(f"运行模拟算法失败: {e}")
    
    def _run_ml_algorithm(self, algorithm: QuantumAlgorithm, 
                         processor: QuantumProcessor, parameters: Dict[str, Any]) -> Dict[str, Any]:
        """运行机器学习算法"""
        try:
            # 构建变分量子电路
            feature_map = EfficientSU2(parameters.get('num_features', 2))
            ansatz = TwoLocal(parameters.get('num_qubits', 4), 'ry', 'cz')
            
            # 创建VQE算法
            vqe = VQE(ansatz=ansatz, optimizer=SPSA())
            
            # 运行算法
            result = vqe.compute_minimum_eigenvalue(parameters.get('hamiltonian'))
            
            return {
                'algorithm_type': 'machine_learning',
                'result': result,
                'optimal_parameters': result.optimal_parameters
            }
            
        except Exception as e:
            logger.error(f"运行机器学习算法失败: {e}")
            raise ValidationError(f"运行机器学习算法失败: {e}")
    
    def _build_quantum_circuit(self, circuit_model: QuantumCircuitModel) -> QuantumCircuit:
        """构建量子电路"""
        qc = QuantumCircuit(circuit_model.qubit_count)
        
        # 添加门操作
        for gate_data in circuit_model.gates:
            gate_type = gate_data.get('type')
            qubits = gate_data.get('qubits', [])
            params = gate_data.get('parameters', [])
            
            if gate_type == 'h':
                qc.h(qubits[0])
            elif gate_type == 'x':
                qc.x(qubits[0])
            elif gate_type == 'y':
                qc.y(qubits[0])
            elif gate_type == 'z':
                qc.z(qubits[0])
            elif gate_type == 'cx':
                qc.cx(qubits[0], qubits[1])
            elif gate_type == 'ry':
                qc.ry(params[0], qubits[0])
            elif gate_type == 'rz':
                qc.rz(params[0], qubits[0])
            elif gate_type == 'measure':
                qc.measure(qubits[0], qubits[0])
        
        return qc
    
    def _build_simulation_circuit(self, parameters: Dict[str, Any]) -> QuantumCircuit:
        """构建模拟电路"""
        num_qubits = parameters.get('num_qubits', 2)
        qc = QuantumCircuit(num_qubits)
        
        # 添加基本门操作
        for i in range(num_qubits):
            qc.h(i)
        
        # 添加纠缠
        for i in range(num_qubits - 1):
            qc.cx(i, i + 1)
        
        # 添加测量
        qc.measure_all()
        
        return qc
    
    def _build_problem_hamiltonian(self, parameters: Dict[str, Any]) -> PauliSumOp:
        """构建问题哈密顿量"""
        # 这里应该根据具体问题构建哈密顿量
        # 这里是一个简单的示例
        from qiskit.opflow import X, Y, Z, I
        
        hamiltonian = X ^ I + I ^ X + Z ^ Z
        return hamiltonian
    
    def _extract_gates(self, qc: QuantumCircuit) -> List[Dict[str, Any]]:
        """提取电路中的门信息"""
        gates = []
        for instruction in qc.data:
            gate_info = {
                'type': instruction.operation.name,
                'qubits': [q._index for q in instruction.qubits],
                'parameters': [float(p) for p in instruction.operation.params]
            }
            gates.append(gate_info)
        return gates
    
    def _create_quantum_states(self, job: QuantumJob, counts: Dict[str, int]) -> None:
        """创建量子状态记录"""
        try:
            for state_str, count in counts.items():
                QuantumState.objects.create(
                    job=job,
                    state_type='measurement',
                    state_vector={'state': state_str, 'count': count},
                    probabilities={'state': state_str, 'probability': count / sum(counts.values())}
                )
        except Exception as e:
            logger.error(f"创建量子状态记录失败: {e}")
    
    def _create_quantum_error(self, processor: QuantumProcessor, error_type: str, 
                             message: str, severity: str, job: Optional[QuantumJob] = None) -> None:
        """创建量子错误记录"""
        try:
            QuantumError.objects.create(
                processor=processor,
                error_type=error_type,
                title=f"量子计算错误: {error_type}",
                message=message,
                severity=severity,
                status='active'
            )
        except Exception as e:
            logger.error(f"创建量子错误记录失败: {e}")
    
    def _log_processor_event(self, processor: QuantumProcessor, event: str, message: str) -> None:
        """记录处理器事件日志"""
        try:
            QuantumLog.objects.create(
                processor=processor,
                level='info',
                message=message,
                source='quantum_service',
                component='processor'
            )
        except Exception as e:
            logger.error(f"记录处理器事件日志失败: {e}")
    
    def _log_algorithm_event(self, algorithm: QuantumAlgorithm, event: str, message: str) -> None:
        """记录算法事件日志"""
        try:
            QuantumLog.objects.create(
                processor=None,
                level='info',
                message=message,
                source='quantum_service',
                component='algorithm'
            )
        except Exception as e:
            logger.error(f"记录算法事件日志失败: {e}")
    
    def _log_circuit_event(self, circuit: QuantumCircuitModel, event: str, message: str) -> None:
        """记录电路事件日志"""
        try:
            QuantumLog.objects.create(
                processor=circuit.processor,
                level='info',
                message=message,
                source='quantum_service',
                component='circuit'
            )
        except Exception as e:
            logger.error(f"记录电路事件日志失败: {e}")
    
    def _log_job_event(self, job: QuantumJob, event: str, message: str) -> None:
        """记录任务事件日志"""
        try:
            QuantumLog.objects.create(
                processor=job.processor,
                level='info',
                message=message,
                source='quantum_service',
                component='job'
            )
        except Exception as e:
            logger.error(f"记录任务事件日志失败: {e}")
    
    def get_processor_metrics(self, processor: QuantumProcessor) -> Dict[str, Any]:
        """获取处理器指标"""
        try:
            metrics = QuantumMetric.objects.filter(processor=processor).order_by('-timestamp')[:100]
            
            return {
                'processor_id': str(processor.id),
                'metrics': [
                    {
                        'name': metric.metric_name,
                        'value': metric.metric_value,
                        'unit': metric.metric_unit,
                        'timestamp': metric.timestamp
                    }
                    for metric in metrics
                ]
            }
        except Exception as e:
            logger.error(f"获取处理器指标失败: {e}")
            return {'error': str(e)}
    
    def get_processor_status(self, processor: QuantumProcessor) -> Dict[str, Any]:
        """获取处理器状态"""
        try:
            return {
                'processor_id': str(processor.id),
                'name': processor.name,
                'status': processor.status,
                'qubit_count': processor.qubit_count,
                'coherence_time': processor.coherence_time,
                'gate_fidelity': processor.gate_fidelity,
                'last_seen': processor.last_seen,
                'capabilities': processor.capabilities
            }
        except Exception as e:
            logger.error(f"获取处理器状态失败: {e}")
            return {'error': str(e)}


# 创建服务实例
quantum_computing_service = QuantumComputingService()
