"""Render bespoke 2-page A4 printable & mobile-friendly large-font cue cards PDF (V2 16-slide edition)."""

from __future__ import annotations

import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT_PDF = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩PPT与讲稿" / "《澳诡实录》上台大字脱稿提词卡_可打印A4版.pdf"
OUT_PDF_COPY = ROOT / "finals_pack" / "01_决赛答辩与游戏展" / "PDF阅读版" / "09B_上台大字脱稿提词卡_A4打印版.pdf"

BROWSER_CANDIDATES = [
    Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
]

HTML = """<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>《澳诡实录》16 页清爽版 · 上台大字脱稿提词卡</title>
<style>
@page {
  size: A4 portrait;
  margin: 7.5mm 9.5mm 7.5mm 9.5mm;
}
* { box-sizing: border-box; }
body {
  font-family: "Noto Sans SC", "Microsoft YaHei", sans-serif;
  color: #1c2a26;
  background: #ffffff;
  margin: 0;
  font-size: 9.1pt;
  line-height: 1.32;
}
.page-break { page-break-before: always; }
.header {
  background: #1d4b73;
  color: #ffffff;
  border-left: 6px solid #b84233;
  border-radius: 6px;
  padding: 8px 13px;
  margin-bottom: 6px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 8px;
}
.header h1 {
  font-family: "Noto Serif SC", "STZhongsong", serif;
  font-size: 13.8pt;
  margin: 0;
  white-space: nowrap;
}
.header .meta {
  font-size: 8.8pt;
  color: #dfeaf4;
  font-weight: 700;
  text-align: right;
  line-height: 1.28;
  white-space: nowrap;
}
.card {
  border: 1.1px solid #d8d3c5;
  border-left: 4.5px solid #1d4b73;
  border-radius: 4px;
  padding: 4.2px 9px;
  margin-bottom: 4.2px;
  background: #faf9f5;
}
.card.climax { border-left-color: #b84233; background: #fff9f7; }
.card.handoff { border-left-color: #c78b2a; background: #fffcf4; }
.card-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 1.5px;
}
.pg { font-weight: 800; font-size: 9.8pt; color: #1d4b73; }
.card.climax .pg { color: #a63426; }
.time {
  font-family: "Bahnschrift", "Noto Sans SC", sans-serif;
  font-weight: 700;
  font-size: 8.8pt;
  color: #1d4b73;
  background: #e7eff6;
  padding: 0.5px 6px;
  border-radius: 8px;
}
.cue { margin: 0; font-size: 9.1pt; color: #202e29; }
.cue strong { color: #133654; background: #e8f0f7; padding: 0 2.5px; border-radius: 2px; }
.cue .cant { color: #b84233; font-weight: 800; }

.hong-card {
  border: 1.4px solid #d5cfc0;
  border-left: 6px solid #1d4b73;
  border-radius: 6px;
  padding: 11px 14px;
  margin-bottom: 10px;
  background: #faf9f5;
}
.hong-card.climax { border-left-color: #b84233; background: #fff9f7; }
.hong-card .pg { font-size: 11.4pt; }
.hong-card .cue { font-size: 10.6pt; line-height: 1.54; }
.redline-box {
  margin-top: 10px;
  border: 1.4px solid #b84233;
  border-radius: 6px;
  padding: 10px 13px;
  background: #fff9f8;
}
.redline-box h2 {
  font-family: "Noto Serif SC", serif;
  font-size: 11.6pt;
  color: #a63426;
  margin: 0 0 5px 0;
}
.redline-box ul { margin: 0; padding-left: 17px; font-size: 9.6pt; line-height: 1.48; }
.redline-box li { margin-bottom: 3px; }
.footer { margin-top: 4px; text-align: center; font-size: 8.2pt; color: #6e7b76; }
</style>
</head>
<body>

<!-- PAGE 1: LI CHENGYUAN (P1-P13) -->
<div class="header">
  <h1>《澳诡实录》终期答辩 · 李丞渊 脱稿提词卡（P1–P13）</h1>
  <div class="meta">目标 ≤ 5 分 30 秒<br>组件自动入场 · 仅 P10 点音频</div>
</div>

<div class="card climax">
  <div class="card-top"><span class="pg">P1｜封面破冰 · 菜农子弟</span><span class="time">0:00 – 0:12 (12s)</span></div>
  <p class="cue"><span class="cant">【粤语】「各位老师大家好——请紧握扶手。」</span>→ 亲口解释队名「菜农子弟」（五位澳门同校老同学）→ 引出 1 分钟实机视频看真实澳门旧城。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P2｜60 秒实机宣传片（左 3/4 视频 + 右 1/4 看点）</span><span class="time">0:12 – 1:12 (60s)</span></div>
  <p class="cue"><strong>全程闭麦不插话！</strong> 实测 59.5 秒自动起播，评委边看边对照右侧 4 个看点。播完「菜農子弟」片尾和弦收尾停 0.5 秒 → 翻页。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P3｜核心玩法循环（3 个真实循环 GIF）</span><span class="time">1:05 – 1:25 (20s)</span></div>
  <p class="cue">参考《港诡实录》经典 <strong>探索 → 追逐 → 解谜</strong> 三段循环：手电探路找线索 → 地形周旋躲追击 → 实物机关推进主线。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P4｜16 枚澳门打卡图鉴与街头 NPC</span><span class="time">1:25 – 1:45 (20s)</span></div>
  <p class="cue">不只做恐怖，更想做成<strong>了解真实澳门的窗口</strong>：完整 16 枚打卡图鉴（葡挞/凉茶/街牌/大三巴/防空洞/黑沙）+ 街头 NPC 对话互动。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P5｜33 路跨海末班车（左 GIF + 右局部特写）</span><span class="time">1:45 – 2:15 (30s)</span></div>
  <p class="cue">五类随机异象（红字枉死坡 / 降调粤语 / <strong>右上车窗手印特写</strong>）→ 还原老巴士仪式：有异常拉<strong>右下红铜铃</strong>退后门，正常走前门，连对 5 次破局。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P6｜场景内直观实物解谜</span><span class="time">2:15 – 2:40 (25s)</span></div>
  <p class="cue">推理<strong>直观好上手，线索全在场景内</strong>：左 十六两杆秤（看账单配重、放错真倾斜）；右 防洪调压台（顺水工顺序拧阀、指针归零退水）。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P7｜故事主线（三人关系图 + 三步冲突）</span><span class="time">2:40 – 3:05 (25s)</span></div>
  <p class="cue">大文、女友嘉敏、亲弟阿豪三人周末游澳门 → 入夜异变，<strong>阿豪挡门牺牲、嘉敏失踪</strong> → 沿旧城留痕追寻真相，双视角呼应破门重逢。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P8｜三大结局分支</span><span class="time">3:05 – 3:20 (15s)</span></div>
  <p class="cue">按抉择与档案收集度收束三结局：<strong>迷失闭环</strong>（误信假门）/ <strong>残缺生还</strong>（救人但旧案未明）/ <strong>破晓真章</strong>（齐证公开真相）。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P9｜美术设计 · 实景 1:1 还原</span><span class="time">3:20 – 3:45 (25s)</span></div>
  <p class="cue"><strong>大三巴、夜探松山防空洞、黑沙海滩</strong>三组实景 1:1 像素还原；大地图复古像素 × 点开右侧 <strong>CTM 投币电话机</strong>切高精拟真反差。</p>
</div>
<div class="card climax">
  <div class="card-top"><span class="pg">P10｜音频设计 · ★ 现场点 4 个圆形 ▶ 键试听！</span><span class="time">3:45 – 4:20 (35s)</span></div>
  <p class="cue">① 点<strong>第 1 行蓝键</strong>听真实澳门巴士四语播报；② 点<strong>第 2 行灰键 → 蓝键</strong>对比「早期串音机械版 vs 五人反复调教纯正粤语」；③ 视时间点<strong>第 3 行红键</strong>播 3 秒 78 转粤剧《蝴蝶梦》。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P11｜程序技术 ①：AI 地图接口规约与切格</span><span class="time">4:20 – 4:45 (25s)</span></div>
  <p class="cue">用接口规约管住 AI：写死 640×360、<strong>32px 网格坐标</strong>、可行走区与无光底片 → 运行时切 20×12 进 TileMapLayer → 美术/碰撞/遮挡完全解耦。</p>
</div>
<div class="card">
  <div class="card-top"><span class="pg">P12｜程序技术 ②：零 Shader 滤镜与手电遮挡算法</span><span class="time">4:45 – 5:10 (25s)</span></div>
  <p class="cue">左：1 张无光底片叠 <strong>CanvasModulate 滤镜</strong>跑三态（省 2/3 作图量）；右：Alpha 算握持挂点 → 鼠标驱动 <strong>PointLight2D</strong> 扇形覆盖 → <strong>LightOccluder2D</strong> 实时裁影。</p>
</div>
<div class="card handoff">
  <div class="card-top"><span class="pg">P13｜开发历程与关键决策 → ★ 唯一一次交棒！</span><span class="time">5:10 – 5:35 (25s)</span></div>
  <p class="cue">① 3D 海岛 Bug 多果断转 2D，参考《港诡实录》立项；② 搜资料 + AI 初稿人工核对；③ 中期加 <strong>16 打卡与 NPC</strong>；④ 自录来不及换<strong>语音大模型+音色转换</strong> → <strong>微笑递麦给洪鈿琰！</strong></p>
</div>

<div class="footer">《澳诡实录》16 页终期答辩提词卡（第 1 页 · 李丞渊持卡） ｜ 2026.12.07 南京大学 111 报告厅</div>

<!-- PAGE 2: HONG DIANYAN (P14-P16) + QA REDLINES -->
<div class="page-break"></div>

<div class="header">
  <h1>《澳诡实录》终期答辩 · 洪鈿琰 脱稿提词卡（P14–P16）</h1>
  <div class="meta">目标 ≤ 1 分 10 秒<br>最后停在 P16 扫码页</div>
</div>

<div class="hong-card">
  <div class="card-top"><span class="pg">P14｜团队分工（微笑接麦 · 轻松自然）</span><span class="time">5:30 – 5:50 (20s)</span></div>
  <p class="cue">
    我们五个人分工很务实：李丞渊负责<strong>全栈程序、光影架构和 AI 管线</strong>，短赛期彻底省掉多人合代码内耗；<br>
    另外四位老友分别把住<strong>体验打磨、粤语听审纠偏、画面品控和零攻略全流程盲测</strong>——像我跑 Demo 提过给拍照加取景框、早期参与录粤语试音，大家一起把体感一点点磨出来。
  </p>
</div>

<div class="hong-card climax">
  <div class="card-top"><span class="pg">P15｜独立澳门 IP 与我们的初心（情感升华重头戏！）</span><span class="time">5:50 – 6:30 (40s)</span></div>
  <p class="cue">
    <strong>① 商业化与独立 IP</strong>：参考校友<strong>「何小涌」</strong>（用一只乌龟做成全澳熟知的原创 IP），我们想把《澳诡实录》孵化成真正由青年打造的<strong>独立澳门文化 IP</strong>，结合 16 枚图鉴融入澳门<strong>「1+4」多元文旅</strong>打卡与文创，后续拓展中葡历史题材续作。<br>
    <strong>② 这部作品对我们 5 个人的意义（放慢语速，走心表达）</strong>：离开澳门来内地求学后，大家都很想念家乡的老街和乡音。这 20 天，五个高中老友从砍掉重来到熬夜磨配音，把记忆里最真实的澳门街巷做成大家玩得到的作品——<strong>它既是我们五个人的青春留念，也是澳门年轻一代迈出原创文化 IP 的第一步。</strong>
  </p>
</div>

<div class="hong-card">
  <div class="card-top"><span class="pg">P16｜致谢与现场扫码游玩（停在此页 · 齐鞠躬）</span><span class="time">6:30 – 6:40 (10s)</span></div>
  <p class="cue">
    <em>（手势大方指向右侧二维码）</em>「谢谢各位评委老师的聆听！<strong>现在掏出手机扫屏幕右侧二维码就可以直接游玩</strong>，敬请各位老师批评指正！」
  </p>
</div>

<div class="redline-box">
  <h2>3 分钟评委追问 · 双人接球分工与 6 条数据口径红线</h2>
  <ul>
    <li><strong>接球分工</strong>：<strong>李丞渊</strong>接「AI 接口规约 / 零 Shader 滤镜 / 手电遮挡算法 / 语音大模型 / 剧情与版权」；<strong>洪鈿琰</strong>接「团队协作 / 真实试玩与试音经历 / 独立澳门 IP 与 1+4 文旅」。</li>
    <li><strong>面对建议铁律</strong>：零辩护，微笑点头记笔记——「谢谢老师指点，我们记下来了，赛后马上优化。」</li>
    <li><strong>光源规模</strong>：说「全项目按房间动态实例化上百处点光源、二十余处物理遮挡体」（不死背无日志的精确计数）。</li>
    <li><strong>整图切格口径</strong>：说「AI 擅长整图氛围、不擅长无缝瓦片；用 32px 网格写死规约，运行时切 20×12 进 TileMapLayer，美术/碰撞/遮挡完全解耦」。</li>
    <li><strong>测试边界</strong>：被问测试时说「用 76 份无头脚本分场景专项回归锁死不穿墙、不卡死底线」（不说一次全绿 400+）。</li>
    <li><strong>版权合规</strong>：坦诚现阶段仅限非商业比赛展示，正式公开发布前会补全游戏内致谢名单并完成参考声纹与音轨商用确权。</li>
  </ul>
</div>

<div class="footer">《澳诡实录》16 页终期答辩提词卡（第 2 页 · 洪鈿琰持卡 ＋ 追问红线） ｜ 总长精准 6 分 40 秒</div>

</body>
</html>
"""


def find_browser() -> Path:
    for p in BROWSER_CANDIDATES:
        if p.exists():
            return p
    raise RuntimeError("Edge/Chrome not found for PDF rendering.")


def main() -> None:
    browser = find_browser()
    OUT_PDF.parent.mkdir(parents=True, exist_ok=True)
    OUT_PDF_COPY.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        html_path = Path(tmp) / "cue_cards_v2.html"
        html_path.write_text(HTML, encoding="utf-8")
        for target in (OUT_PDF, OUT_PDF_COPY):
            cmd = [
                str(browser),
                "--headless=new",
                "--disable-gpu",
                "--no-sandbox",
                "--no-pdf-header-footer",
                f"--print-to-pdf={target.resolve()}",
                html_path.resolve().as_uri(),
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            print(f"OK  {target} ({target.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
