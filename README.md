# domain-scanner

一个面向 `.com` 域名批量可用性扫描的 Go 工具仓库。当前这份仓库已经不是单纯的上游通用示例，而是**带在线看板、结果汇总页、HTTPS 公网访问、按类型详情页**的实际部署版本。

## 当前线上地址

- 总看板：`https://hk.types.de5.net`
- 可用域名汇总页：`https://hk.types.de5.net/available.html`
- 可用域名 TXT 导出：`https://hk.types.de5.net/available.txt`
- 各类型结果页：`https://hk.types.de5.net/type-*.html`

## 当前已落地能力

### 1. 扫描能力
支持以下几类 `.com` 域名扫描：

- 4 位纯数字
- 5 位纯数字
- 4 位纯字母
- 全量 5 位纯字母
- 6–9 位英文单词
- 4 位英文词，前面加 1 个字母或后面加 1 个字母
- 5 位英文词，前面加 1 个字母或后面加 1 个字母
- 8 字母以内连写短句 / 简写 / 情绪表达 / 口号感风格短词

### 2. 页面能力
当前线上看板已支持：

- HTTPS 公网访问
- 上海时间显示（CST）
- 浏览器每 30 秒自动刷新
- 每类候选量展示
- 每类预计完成时间展示（估算）
- 每类已发现结果数展示
- 每类可点击进入单独结果页
- 汇总可用域名页面
- TXT 导出

### 3. 当前展示口径
为了避免误导，页面当前**不展示不可靠的“已扫数量 / 进度百分比”**。

保留的展示项为：
- 候选量
- 预计完成时间
- 当前已发现
- 详情页结果

## 仓库结构

当前实际部署相关的关键文件：

- `main.go`：扫描主程序入口
- `scanner`：现成编译产物（部署机可直接运行）
- `scripts/update_dashboard.py`：看板与结果页生成脚本
- `www/index.html`：生成后的首页
- `www/status.json`：生成后的状态文件
- `words_5.txt`：部分词典输入样例
- `max_scan.sh` / `max_3.sh` / `scan_words.sh`：仓库中原有的扫描脚本示例

## 线上部署口径

当前真实部署环境中，相关目录如下：

- 运行根目录：`/opt/domain-scanner`
- 仓库目录：`/opt/domain-scanner/repo`
- 扫描脚本目录：`/opt/domain-scanner/scripts`
- 页面目录：`/opt/domain-scanner/www`
- 日志目录：`/opt/domain-scanner/logs`
- 词典目录：`/opt/domain-scanner/dicts`
- 结果目录：`/opt/domain-scanner/results`

看板由 `scripts/update_dashboard.py` 定时生成，再由 nginx 对外提供 HTTPS 访问。

## 命令行用法

仓库核心仍然是 Go 扫描器，基础调用方式如下：

```bash
go run main.go [options]
```

常用参数：

- `-l`：长度
- `-s`：后缀，如 `.com`
- `-p`：模式
  - `d`：数字
  - `D`：字母
  - `a`：字母数字混合
- `-dict`：字典文件（每行一个候选词）
- `-r`：正则过滤
- `-workers`：并发数
- `-delay`：查询间隔（毫秒）
- `-show-registered`：输出已注册域名
- `-force`：跳过大任务警告

示例：

### 扫 4 位纯数字 `.com`
```bash
go run main.go -l 4 -s .com -p d -workers 12 -force
```

### 扫 5 位纯字母 `.com`
```bash
go run main.go -l 5 -s .com -p D -workers 12 -force
```

### 用词典扫描英文词 `.com`
```bash
go run main.go -dict words.txt -s .com -workers 12
```

### 用词典扫描并配正则过滤
```bash
go run main.go -dict words.txt -s .com -r '^[a-z]{4,8}$' -workers 12
```

## 当前维护约定

这份仓库后续按下面口径维护：

- 线上改动完成后，要同步回仓库
- 每次实质更新后，要上传 GitHub 做版本更新
- README 必须与当前真实行为保持一致
- 不把临时运行改动长期留在部署目录而不回灌仓库

## 说明

如果你看到线上页面和 README 不一致，以最新仓库提交为准；如果仓库代码和线上运行目录不一致，应先把线上有效版本回灌仓库，再继续迭代。
