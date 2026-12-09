# GMFENG EDU Intelligence
第一阶段静态站点。运行 `python -m http.server 8000`，访问 http://localhost:8000 。
将本目录上传到独立 GitHub 仓库 gmfeng-edu；Cloudflare Pages 连接该仓库，框架选 None，构建命令留空，输出目录为根目录。部署后在 Custom domains 添加 edu.gmfeng.com，并按 Cloudflare 提示配置 DNS。不要修改 news.gmfeng.com。
初始数据没有虚构新闻或日期。data.json 可录入核实后的资讯，字段 title, summary, source, url, category, region, published。官方入口为初始候选，尚未在线验证。第一阶段没有自动采集、AI 翻译或账户系统。
