"""Render bespoke A4 printable & mobile-friendly large-font cue cards PDF for 《澳诡实录》."""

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
<title>《澳诡实录》上台大字脱稿提词卡</title>
<style>
@page {
  size: A4 portrait;
  margin: 8mm 10mm 8mm 10mm;
}
* { box-sizing: border-box; }
body {
  font-family: "Noto Sans SC", "Microsoft YaHei", sans-serif;
  color: #14221b;
  background: #ffffff;
  margin: 0;
  font-size: 9.9pt;
  line-height: 1.38;
}
.page-break { page-break-before: always; }
.header {
  background: #0e1b16;
  color: #f5eedb;
  border-left: 6px solid #d9a84e;
  border-radius: 6px;
  padding: 9px 14px;
  margin-bottom: 8px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
}
.header h1 {
  font-family: "Noto Serif SC", "STZhongsong", serif;
  font-size: 14.5pt;
  margin: 0;
  color: #f5eedb;
  white-space: nowrap;
}
.header .meta {
  font-size: 9.2pt;
  color: #d9a84e;
  font-weight: 700;
  text-align: right;
  line-height: 1.32;
  white-space: nowrap;
}
.card {
  border: 1.3px solid #c9be9e;
  border-left: 5px solid #0e1b16;
  border-radius: 5px;
  padding: 5.5px 10px;
  margin-bottom: 5.5px;
  background: #fdfcf7;
}
.card.climax {
  border-left-color: #b83b32;
  background: #fff9f6;
}
.card.handoff {
  border-left-color: #d9a84e;
  background: #fffcf2;
}
.card-top {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  margin-bottom: 3px;
  border-bottom: 1px dashed #dcd4be;
  padding-bottom: 2px;
}
.pg {
  font-weight: 800;
  font-size: 11.4pt;
  color: #0e1b16;
}
.time {
  font-family: "Bahnschrift", "Noto Sans SC", sans-serif;
  font-weight: 700;
  font-size: 10.2pt;
  color: #9e6f1e;
  background: #f4ebd2;
  padding: 1px 7px;
  border-radius: 10px;
}
.click {
  font-weight: 700;
  font-size: 9.2pt;
  color: #b83b32;
  margin-left: 6px;
}
.cue {
  margin: 0;
  font-size: 9.9pt;
  color: #1c2b23;
}
.cue strong {
  color: #0b2419;
  background: #f5ead0;
  padding: 0 3px;
  border-radius: 2px;
}
.cue .cantonese {
  color: #a1271e;
  font-weight: 800;
}
.hong-card {
  border: 1.6px solid #c9be9e;
  border-left: 6px solid #0e1b16;
  border-radius: 6px;
  padding: 12px 15px;
  margin-bottom: 12px;
  background: #fdfcf7;
}
.hong-card .cue {
  font-size: 11.6pt;
  line-height: 1.62;
}
.redline-box {
  margin-top: 14px;
  border: 1.5px solid #b83b32;
  border-radius: 6px;
  padding: 11px 14px;
  background: #fff8f7;
}
.redline-box h2 {
  font-family: "Noto Serif SC", serif;
  font-size: 12.2pt;
  color: #9c251d;
  margin: 0 0 6px 0;
}
.redline-box ul {
  margin: 0;
  padding-left: 18px;
  font-size: 10.2pt;
  line-height: 1.54;
}
.redline-box li { margin-bottom: 3px; }
.footer {
  margin-top: 8px;
  text-align: center;
  font-size: 8.8pt;
  color: #6b7b72;
}
</style>
</head>
<body>

<!-- PAGE 1: LI CHENGYUAN -->
<div class="header">
  <div>
    <h1>《澳诡实录》终期答辩 · 李丞渊 脱稿提词卡（P1–P9）</h1>
  </div>
  <div class="meta">目标 ≤ 5 分 30 秒<br>全场仅按 9 次翻页笔</div>
</div>

<div class="card climax">
  <div class="card-top">
    <span class="pg">P1｜开场破冰 · 粤语起头</span>
    <span><span class="time">0:00 – 0:15 (15s)</span><span class="click">[第 1 次翻页]</span></span>
  </div>
  <p class="cue"><span class="cantonese">【粤语】「各位老师大家好——请紧握扶手。」</span>（若有双麦，第一句两人齐声粤语问好）→ 每个澳门人坐巴士都在听 → 转折：<strong>光鲜亮丽的赌城背后，真正的澳门</strong> → 立刻按翻页放片！</p>
</div>

<div class="card">
  <div class="card-top">
    <span class="pg">P2｜50 秒实机原声预告片</span>
    <span><span class="time">0:15 – 1:05 (50s)</span><span class="click">[第 2 次翻页]</span></span>
  </div>
  <p class="cue"><strong>全程闭麦不插话！</strong>静听四语广播、阿豪倒地、实拍闪切 99 级、粤剧杆秤、33 路红铃与「阿豪呢？」。等结尾破晓和弦收尾 <strong>停 0.5 秒留余韵</strong> → 按翻页。</p>
</div>

<div class="card">
  <div class="card-top">
    <span class="pg">P3｜双核定位与核心循环</span>
    <span><span class="time">1:05 – 1:30 (25s)</span><span class="click">[第 3 次翻页]</span></span>
  </div>
  <p class="cue">队名「菜农子弟」（澳门菜农子弟学校 5 老友）· <strong>7 实景章节 ＋ 16 枚图鉴</strong> → 玩法参考《港诡实录》<strong>「探索 · 追逐 · 解谜」循环</strong>（360° 手电探路 / 定身与拉铁桶脱险 / 实物机关）→ 双核王牌：<strong>真实澳门全粤语氛围 ＋ 摸得着的实物交互</strong>。</p>
</div>

<div class="card">
  <div class="card-top">
    <span class="pg">P4｜核心体验 ①：33 路跨海末班车</span>
    <span><span class="time">1:30 – 2:20 (50s)</span><span class="click">[第 4 次翻页]</span></span>
  </div>
  <p class="cue">三层澳门本土设计：① <strong>耳朵判伪</strong>：首趟正常记真人粤/葡/普/英四语广播，异象拍手印、红字「枉死坡」＋ 降调阴森纯粤语；② <strong>真实仪式感</strong>：发现不对先拉<strong>红色铜铃</strong>再退后门，正常走前门；③ <strong>嵌主线</strong>：拿第三章时刻表上车，连对 5 次翻车跌入黑沙海滩。</p>
</div>

<div class="card">
  <div class="card-top">
    <span class="pg">P5｜核心体验 ②：摸得着的物理手感</span>
    <span><span class="time">2:20 – 3:05 (45s)</span><span class="click">[第 5 次翻页]</span></span>
  </div>
  <p class="cue">拒绝枯燥输密码：左 <strong>第三章十六两杆秤</strong>（账单推「饥+寒+贪＝8 两」，放错真倾斜，弹锁刷拎刀屠夫狂追）；右 <strong>第五章防洪调压台</strong>（真水工顺序「停进水→开旁通→泄压」，kPa 归零退水）；底 <strong>公平容错</strong>（无强闪靠走位能过、手电微光保底、按 H 三段提示）。</p>
</div>

<div class="card climax">
  <div class="card-top">
    <span class="pg">P6｜叙事核心：细银尾戒与亲情因果</span>
    <span><span class="time">3:05 – 3:40 (35s)</span><span class="click">[第 6 次翻页]</span></span>
  </div>
  <p class="cue">序章买葡挞埋<strong>细银尾戒 ＋ 「两短一长」暗号</strong> → 亲控阿豪合闸、挡门倒地 → 道具严守因果：嘉敏手机落 304 后彻底失联，靠粉笔/录音机/时刻表留痕 → 终章切嘉敏敲「两短一长」＋ 肉铺带银尾戒断指识破假门 → 破门后问出<strong>「阿豪呢？」</strong>（停 0.5s），惊吓落回亲情分量。</p>
</div>

<div class="card">
  <div class="card-top">
    <span class="pg">P7｜视听艺术：实地采风 × 29 条粤语</span>
    <span><span class="time">3:40 – 4:15 (35s)</span><span class="click">[第 7 次翻页]</span></span>
  </div>
  <p class="cue">视觉反差：640×360 像素不是凭空编——指左上<strong>夜探松山防空洞实拍 1:1 还原铁门</strong> ＋ <strong>成年 7 头身</strong>撑住牺牲分量 × 点开 CTM 拨号盘切高精拟真。声景死磕：真人四语 ＋ 78 转《蝴蝶梦》 ＋ 粤语队友逐句打回，男声切原生粤语克隆模型＋人声闪避，磨出 <strong>29 条港澳粤语</strong>。</p>
</div>

<div class="card">
  <div class="card-top">
    <span class="pg">P8｜AI 管线与工程实干</span>
    <span><span class="time">4:15 – 5:00 (45s)</span><span class="click">[第 8 次翻页]</span></span>
  </div>
  <p class="cue"><strong>人控架构与规格，AI 高效执行</strong>：左 <strong>1 张 32px 素颜底片 ＋ Godot 零 Shader</strong> 算三态氛围与手电实时阴影（省 2/3 出图量、挪床碰撞同步）；右 <strong>684 KB 思源宋体子集</strong>破中文空白、免配置单线程网页版四端零报错秒开 ＋ <strong>76 份无头脚本</strong>几秒查完不穿墙不卡死。</p>
</div>

<div class="card handoff">
  <div class="card-top">
    <span class="pg">P9｜项目管理与真实迭代 → ★ 唯一一次交棒！</span>
    <span><span class="time">5:00 – 5:30 (30s)</span><span class="click">[第 9 次翻页 + 递麦]</span></span>
  </div>
  <p class="cue"><strong>不恋战、敢止损</strong>：11.8 砍掉失控 3D 原型，11.9 凌晨立 005 样板重开 2D → 第五章鞋印枯燥整章重做黑沙潮线+屠夫 → 血盆椭圆抠图 / 相机加取景框 / 换原生粤语模型 → <strong>自然微笑侧身递麦：「下面把话筒交给澳门同窗洪鈿琰！」</strong></p>
</div>

<div class="footer">《澳诡实录》终期答辩提词卡（第 1 页 · 李丞渊持卡） ｜ 2026.12.07 南京大学 111 报告厅</div>

<!-- PAGE 2: HONG DIANYAN + QA REDLINES -->
<div class="page-break"></div>

<div class="header">
  <div>
    <h1>《澳诡实录》终期答辩 · 洪鈿琰 脱稿提词卡（P10–P11）</h1>
  </div>
  <div class="meta">目标 ≤ 1 分 10 秒<br>仅按 1 次翻页笔 · 停 P11 大码</div>
</div>

<div class="hong-card">
  <div class="card-top">
    <span class="pg">P10｜团队真实分工（接过话筒 · 微笑自然开讲）</span>
    <span><span class="time">5:30 – 5:55 (25s)</span><span class="click">[第 10 次翻页]</span></span>
  </div>
  <p class="cue">
    ① <strong>务实分工</strong>：20 天极限冲刺，李丞渊<strong>单人全栈写代码</strong>，彻底省掉多人合并代码的冲突内耗；我们另外四位澳门老友充当<strong>最挑剔的第一批玩家、粤语把关和创意参谋</strong>（逐句听审串音 / 盯画面抠图 / 零攻略盲测卡点）。<br>
    ② <strong>真实亲历</strong>：我自己跑 Demo 试玩提过像<strong>相机拍照界面加取景框</strong>这类手感细节，早期还亲自录过粤语试音干声（虽然后来为全剧声线统一换了原生粤语克隆模型），大家一起把家乡故事一点点磨出来特别踏实。→ 按翻页进 P11。
  </p>
</div>

<div class="hong-card climax">
  <div class="card-top">
    <span class="pg">P11｜澳门前景与强记忆点扫码收尾（给足气场！）</span>
    <span><span class="time">5:55 – 6:40 (45s)</span><span class="click">[停在本页 · 齐鞠躬]</span></span>
  </div>
  <p class="cue">
    作为土生土长的澳门人，三条很落地的未来路线：<br>
    ① <strong>15 分钟免费 Demo 冲 Steam 新品节</strong>：切出「304 猫眼 ＋ 33 路红铃」精华段适合大湾区主播弹幕互动；全员澳门人去大三巴/33 路/黑沙拍「实景对比游戏像素」短视频冷启动；<br>
    ② <strong>16 枚图鉴对接澳门「1+4」多元文旅</strong>：近期日本都市传说游戏首站快闪落在香港、大湾区受众扎实，未来可联动历史城区做实景打卡和文创快闪；<br>
    ③ <strong>续作深挖中葡历史与葡韵文化</strong>：本作聚焦华人老街烟火，澳门独有的中葡交融题材还有巨大延展空间。<br>
    ★ <strong>情怀与终极钩子</strong>：母校菜农子弟学校走出过全澳熟知的原创 IP<strong>「何小涌」</strong>，让我们相信澳门年轻人也能做出属于自己的文化作品。<em>（大方手势指向右下角大码）</em> 各位老师现在就能掏出手机扫大屏右下角二维码——<strong>我们配了国内直连免科学上网链接</strong>，5 秒点开就能玩大三巴和 33 路，亲身走进<strong>光鲜亮丽的赌城背后，真正的澳门</strong>！谢谢大家，请各位评委老师点评！
  </p>
</div>

<div class="redline-box">
  <h2>3 分钟评委点评 · 双人接球分工与 6 条数据口径红线（绝不踩坑）</h2>
  <ul>
    <li><strong>接球分工</strong>：<strong>李丞渊</strong>接「AI 工程/架构/零 Shader/76 份测试/粤语克隆/七章因果/版权合规」；<strong>洪鈿琰</strong>接「团队分工/试玩反馈细节/早期试音/澳门本土文化与 1+4 文旅延展」。</li>
    <li><strong>面对批评铁律</strong>：零辩护！先微笑点头记笔记——「谢谢老师点出这个问题，我们记下来了，赛后立刻优化。」</li>
    <li><strong>光源规模</strong>：说「全项目累计上百处光源、二十余处物理遮挡体」（绝不死背无日志的精确数字）。</li>
    <li><strong>网页跨端</strong>：说「684 KB 思源宋体子集、单线程免配置 WebGL2，四端实测零报错秒开，现场已备国内免梯直连二维码」。</li>
    <li><strong>测试边界</strong>：说「76 份无头脚本按场景分批专项回归，守住不穿墙、不卡死底线」（不说一次全绿 400+）。</li>
    <li><strong>版权合规</strong>：坦诚说明目前仅限非商业比赛展示，正式公开发布前会补游戏内完整致谢名单并完成声纹/音轨商用确权。</li>
  </ul>
</div>

<div class="footer">《澳诡实录》终期答辩提词卡（第 2 页 · 洪鈿琰持卡 ＋ 追问红线） ｜ 总长卡在 6 分 40 秒（留 20 秒缓冲）</div>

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
        html_path = Path(tmp) / "cue_cards.html"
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
