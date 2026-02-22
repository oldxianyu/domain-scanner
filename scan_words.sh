#!/bin/bash

# ==========================================
# 5字母英文单词 .de 域名读取查询脚本
# ==========================================

DICT_FILE="words_5.txt"     # 你刚刚生成的词库文件
SUFFIX=".de"                # 查询的域名后缀
AVAILABLE_LOG="success_5de_words.txt" # 扫到可用的保存在这里

echo "=========================================="
echo "🚀 开始读取 $DICT_FILE 并查询 $SUFFIX 域名"
echo "=========================================="

# 检查字典文件是否存在
if [ ! -f "$DICT_FILE" ]; then
    echo "❌ 找不到 $DICT_FILE 文件，请确保词库在当前目录下！"
    exit 1
fi

# 统计总数
TOTAL=$(wc -l < "$DICT_FILE")
CURRENT=0

echo "📊 总计需要查询: $TOTAL 个单词"
echo "💡 提示：为防止被德国域名注册局(DENIC)拉黑服务器IP，已设置安全查询间隔。"
echo "------------------------------------------"

# 逐行读取词库
while IFS= read -r word; do
    # 清理单词里的杂质（去空格、去换行）
    word=$(echo "$word" | tr -d '\r' | tr -d ' ' | tr -d '\n')
    
    # 如果是空行则跳过
    if [ -z "$word" ]; then continue; fi

    domain="${word}${SUFFIX}"
    CURRENT=$((CURRENT + 1))

    # 执行 whois 查询，寻找 "Status: free" 标识 (说明未注册)
    result=$(whois -h whois.denic.de "$domain" 2>/dev/null | grep -i "Status: free")

    if [ -n "$result" ]; then
        # 查到了！换行打印并写入文件
        echo -e "\r[✅ 恭喜可用] $domain  (已保存到 $AVAILABLE_LOG)"
        echo "$domain" >> "$AVAILABLE_LOG"
    else
        # 没查到或者被注册了，在同一行刷新进度，保持界面干净
        printf "\r[🔍 扫描进度]: %d/%d | 正在查询: %-15s" "$CURRENT" "$TOTAL" "$domain"
    fi

    # ⚠️ 核心防封机制：.de 官方接口非常严格，休眠 1.5 秒防止 IP 被直接封禁
    sleep 1.5

done < "$DICT_FILE"

echo -e "\n\n🎉 字典全部扫描完成！"
echo "🏆 如果有扫到可用的，都保存在这个文件里了: $AVAILABLE_LOG"
