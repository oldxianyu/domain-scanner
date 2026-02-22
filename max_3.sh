#!/bin/bash

# ==========================================
# 3位纯字母 .de 域名极限扫描脚本
# ==========================================

# 核心参数配置
WORKERS=200       # 最大并发线程数 (如果报错多，请调低到 50-100)
DELAY=50          # 请求延迟(毫秒) (如果被封 IP，请调高到 500-1000)
LENGTH=3          # 域名长度 (已修改为3位)
SUFFIX=".de"      # 域名后缀
PATTERN="D"       # 纯字母模式
LOG_FILE="scan_3de_max.log" # 日志文件 (已修改为3de)

echo "=========================================="
echo "🚀 准备启动极限扫描模式"
echo "目标: $LENGTH 位 $SUFFIX 域名"
echo "并发: $WORKERS 线程"
echo "延迟: $DELAY 毫秒"
echo "=========================================="

# 杀掉可能正在运行的旧扫描进程，防止冲突
pkill -f "main.go -l $LENGTH -s $SUFFIX"
sleep 2

# 使用 stdbuf 强制无缓冲输出，配合 nohup 后台运行
nohup stdbuf -oL go run main.go \
    -l $LENGTH \
    -s $SUFFIX \
    -p $PATTERN \
    -workers $WORKERS \
    -delay $DELAY \
    -force > $LOG_FILE 2>&1 &

echo "✅ 扫描已成功在后台启动！"
echo "------------------------------------------"
echo "📊 实时查看进度请运行: tail -f $LOG_FILE"
echo "🏆 查看可用域名请运行: cat available_domains_D_${LENGTH}_${SUFFIX}.txt"
echo "=========================================="
