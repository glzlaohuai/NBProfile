# hiimobapps 作品集主页

hiimobapps 全部 App 与游戏的作品集主页，发布在 GitHub Pages：<https://glzlaohuai.github.io/NBProfile/>（中文版 <https://glzlaohuai.github.io/NBProfile/zh/>）。英文版位于 `/`，简体中文版位于 `/zh/`；另有 `404.html`、`sitemap.xml`、`robots.txt`。

另有一套 Panic 风格的设计备选：英文 `/panic/`、中文 `/zh/panic/`，与主页面共用同一份数据和文案，带 `noindex`、不进 sitemap，也不会发布，只在本地预览。

纯静态 HTML/CSS/JS，只用系统字体，没有框架、没有统计、没有第三方请求。和其他 `*-site` 仓库一样：改 `tools/` 里的数据和文案，再运行脚本重新生成页面。

## 目录

- `tools/apps.json`：每个 App 的分区、磁贴尺寸、状态、平台、定价类型和链接（与语言无关）
- `tools/i18n/en.json`、`tools/i18n/zh.json`：全部文案，包括每个 App 的名称、标语和简介；`panic` 下是 Panic 版独有的句子
- `tools/build_site.py`：只用标准库，生成 `index.html`、`zh/index.html`、`panic/index.html`、`zh/panic/index.html`、`404.html`、`sitemap.xml`、`robots.txt`
- `tools/build_assets.py`：从相邻的 App 仓库收集图标、截图、视频和像素宠物帧，并压缩到 `assets/`（需要 Pillow）
- `tools/check_site.py`：检查本地资源、页内锚点、图片 alt、第三方加载；加 `--online` 还会逐个请求外链
- `assets/styles.css`、`assets/site.js`：样式与少量渐进增强（Dock 放大、主题切换、滚动渐显、视频按需播放、飘雪、复制邮箱、Panic 版的“选择作品”跳转）
- `assets/panic.css`：Panic 风格版的样式（只有浅色）
- `.github/workflows/pages.yml`：推送到 `main` 后检查页面并发布 Bento 版

## 常用命令

```sh
python3 tools/build_assets.py      # 素材有变化时运行；会读取 ../NotchAny、../pasteman-site 等仓库
python3 tools/build_site.py        # 生成页面
python3 tools/build_site.py --check
python3 tools/check_site.py        # 可加 --online
python3 -m http.server 4173        # 本地预览 http://127.0.0.1:4173/zh/
```

## 常见修改

- **App 上架了**：在 `tools/apps.json` 里把 `status` 从 `soon` 改成 `live`，补上 `app_store_id`，再运行 `build_site.py`。目前 MDMan 和 FancyWeather 标为“即将上架”。
- **新增一个 App**：在 `apps.json` 的 `apps` 和对应 `sections` 里加一条，在两个 i18n 文件的 `apps` 里写名称、标语、简介；在 `build_assets.py` 的 `ICONS`（以及需要时的 `SHOTS`）里加素材来源；最后在 `build_site.py` 的 `visual()` 里决定磁贴配图。磁贴尺寸可选 `2x2`、`2x1`、`1x2`、`1x1`，每个分区用 4 列网格拼满即可。
- **价格**：页面只写“免费 / 付费 / 免费试用”这类类型，不写具体金额，避免和各地区 App Store 价格不一致。
- **ICP 备案号**：备案通过后填进 `tools/build_site.py` 顶部的 `ICP`，页脚会显示并链接到 `beian.miit.gov.cn`。
- **网址**：`build_site.py` 顶部的 `SITE_URL` 决定 canonical、hreflang、Open Graph、JSON-LD、sitemap 和 404 页里的绝对地址；页内链接都是相对路径，所以在任何目录下预览都能用。404 页例外：它会出现在任意路径下，所以用 `SITE_URL` 的绝对路径，从仓库根目录本地预览时它的图片会缺失，部署后正常。
- **文案长度**：磁贴高度会随内容自动增高，但标语和简介仍建议控制在中文 16 / 42 字、英文 42 / 95 字符以内，保持网格整齐。中文标题与短句只在空格和标点处断行。
- **采用 Panic 版作为主页**：在 `build_site.py` 的 `outputs()` 里把 `panic_page()` 的输出改到 `index.html` 与 `zh/index.html`，并去掉 `noindex`；不再需要的一版连同样式表一起删除即可。

## 设计参考

主页面是 Apple 风格的 Bento 网格作品集：

- Bento 网格布局与“复制邮箱”联系卡：Dribbble 上 Tamer Magdy 的 [Bento-grid Portfolio](https://dribbble.com/shots/23671551-Bento-grid-Portfolio)、MohammadHadi Ahmadian 的 [Bento Grid | Portfolio](https://dribbble.com/shots/24667189-Bento-Grid-Portfolio)
- 磁贴使用各 App 的品牌色并放真实界面：[Iconfactory](https://iconfactory.com)、[Lickability](https://www.lickability.com)、[Bjango](https://bjango.com)
- 标题 + 数据 + 分类的首屏：[Sindre Sorhus · Apps](https://sindresorhus.com/apps)
- 用一句话作分区标题：[Panic](https://panic.com)
- 以图标为主角的 Dock：Dribbble 上 Igor Savelev 的 [App Icon Design Collection](https://dribbble.com/shots/27419866-App-Icon-Design-Collection-iOS-Icons-for-Indie-Apps)

Panic 风格版参考 [Panic](https://panic.com) 的电影感主打作品、细体彩色的整句标题、大图标、斜切分界与深色求助页脚。

## 部署

推送到 `main` 会触发 `.github/workflows/pages.yml`：先运行 `build_site.py --check` 和 `check_site.py`，通过后只把 Bento 版发布到 GitHub Pages，即 `index.html`、`zh/index.html`、`404.html`、`robots.txt`、`sitemap.xml` 和 `assets/`（不含 `panic.css`）。Panic 版、`tools/` 和 README 都不会发布。仓库的 Pages 来源设为 “GitHub Actions”，也可以在 Actions 页面手动重新运行。

改用自定义域名（例如 `apps.hiimobapps.cn`）的步骤：

1. 把 `SITE_URL` 改成 `https://apps.hiimobapps.cn/`，运行 `python3 tools/build_site.py` 后提交。
2. 在域名的 DNS 里加一条 CNAME：`apps` → `glzlaohuai.github.io`（根域名则是指向 GitHub Pages 的 A 记录）。目前 `hiimobapps.cn` 和 `www` 指向自建的 nginx 服务器，用于 ICP 备案，切换前要先确认备案要求。
3. 在仓库 Settings → Pages 填写同一个域名，或运行 `gh api -X PUT repos/glzlaohuai/NBProfile/pages -f cname=apps.hiimobapps.cn`，等证书签发后勾选 Enforce HTTPS。

在 DNS 生效之前不要先填自定义域名，否则 `glzlaohuai.github.io/NBProfile/` 会跳转到还打不开的新域名。

已知问题：`glzlaohuai.github.io` 根目录的 pwa-demo 注册了作用域为整个域名的 service worker，它的导航回退会接管 `/NBProfile/`。打开过 pwa-demo 的浏览器再访问本站，看到的是 pwa-demo；在开发者工具 Application → Service Workers 里注销它，或用无痕窗口即可。改用自定义域名后本站不再受影响；也可以在 pwa-demo 的 Workbox 配置里用 `navigateFallbackAllowlist` 把导航回退限制在它自己的路径。
