#!/bin/bash

# 安全扫描脚本
# 用于检查系统安全配置和潜在安全风险

echo "开始安全扫描..."

# 1. 检查开放端口
echo "检查开放端口..."
netstat -tuln | grep LISTEN

# 2. 检查进程
echo "检查运行进程..."
ps aux | grep -E "(nginx|django|postgres|redis)"

# 3. 检查文件权限
echo "检查关键文件权限..."
ls -la /etc/nginx/nginx.conf
ls -la /var/log/nginx/
ls -la /etc/postgresql/

# 4. 检查日志文件
echo "检查日志文件..."
tail -n 20 /var/log/nginx/access.log
tail -n 20 /var/log/nginx/error.log

# 5. 检查SSL证书
echo "检查SSL证书..."
if [ -f "/etc/ssl/certs/nginx-selfsigned.crt" ]; then
    openssl x509 -in /etc/ssl/certs/nginx-selfsigned.crt -text -noout
else
    echo "SSL证书未找到"
fi

# 6. 检查防火墙状态
echo "检查防火墙状态..."
ufw status

# 7. 检查系统更新
echo "检查系统更新..."
apt list --upgradable

# 8. 检查磁盘使用
echo "检查磁盘使用..."
df -h

# 9. 检查内存使用
echo "检查内存使用..."
free -h

# 10. 检查CPU使用
echo "检查CPU使用..."
top -bn1 | grep "Cpu(s)"

echo "安全扫描完成"
