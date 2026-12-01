# IDC 栏目包装候选与 RD120 复核

2026-12-01 · EXP-13、RD120

- `production.py new` 与 `revalidate` 共用候选的栏目合成。核对两个独立画面、已配置的配乐源、出片及字幕身份。当期栏目修订成片的维护者认可已登记在本机原交付下。
- 用 `python -m unittest discover -s skills/news-to-video/scripts -p 'test_idc_bookends.py'` 生成两段画面和合成音，验证缺尾幕、错误曲目、正文像素与字幕平移。真实成片、冻结口播、配乐原始文件及运行配置留在维护者环境。
- 11 月 30 日公开依赖 EXP-11、EXP-12 的 Windows 静音／字幕复现、Python 回归和资产检查已通过。[对应提交](https://github.com/leongaooo/daily-media-lab/commit/7d730b967e93cb51c672507dcd9962ee4825bc95)
- RD120 维护者认可 B r2 的短段与左右联动。597 帧完整解码，工程恢复逐字节一致。下一期加入可核对的镜头 ID、证据 ID、时间码、正式成片身份与工时。待观众自由复述、手机、耳机和扬声器实测。
