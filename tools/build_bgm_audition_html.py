"""Generate a sleek local interactive HTML audition board for all 19 REAL human-composed BGM candidates
(6 Opening A, 8 Core Horror/Chase B, 5 Ending C) plus the CC-BY Cantonese Opera stage PiP preview."""

from __future__ import annotations

from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parent.parent
PACK_DIR = ROOT / "finals_pack" / "05_本地试玩成品包_不入Git" / "答辩视频与GIF" / "BGM候选试听包"
OPERA_WEBM = ROOT / "docs" / "build_reports" / "trailer_v6_work" / "opera_pip" / "cantonese_opera_stage_ccby.webm"
FFMPEG = Path(r"C:\Users\29613\AppData\Local\JianyingPro\Apps\9.2.0.13524\ffmpeg.exe")

TRACKS = {
    "A": [
        ("A1", "A1_傍晚温柔原声钢琴_KevinMacLeod_EveningFall.mp3", "Kevin MacLeod · Evening Fall (Piano)", "纯净克制的傍晚独奏原声钢琴，像周末坐车过海的安静惬意；和钢琴系惊悚主曲衔接极自然"),
        ("A2", "A2_柔和旅行钢琴_KevinMacLeod_TouchingMoments4.mp3", "Kevin MacLeod · Touching Moments 4", "柔美中藏着一丝若有似无的宿命忧伤，像是「原本只是周末游」的隐晦伏笔"),
        ("A3", "A3_轻快港澳假日爵士_KevinMacLeod_BossaAntigua.mp3", "Kevin MacLeod · Bossa Antigua", "轻快度假感巴萨诺瓦爵士（吃葡挞/逛澳门氛围），入夜一刀切恐怖时反差极强"),
        ("A4", "A4_温暖原声吉他轻风_KevinMacLeod_PorchSwingDaysSlower.mp3", "Kevin MacLeod · Porch Swing Days", "阳光温暖的原声木吉他拨弦，画面感清爽自然，完全没有史诗或 AI 味"),
        ("A5", "A5_纯净生活感钢琴_Mixkit_PianoReflections.mp3", "Mixkit · Piano Reflections", "明亮温柔的现代电影生活感独奏钢琴，情绪温暖干净"),
        ("A6", "A6_港风微醺怀旧爵士_Mixkit_SadJazz.mp3", "Mixkit · Sad Jazz", "王家卫式老港片傍晚微醺爵士钢琴＋轻刷鼓，澳门旧城烟火与年代感拉满"),
    ],
    "B": [
        ("B1", "B1_阴森诡异恐怖钢琴_Mixkit_PianoHorror.mp3", "Mixkit · Piano Horror", "【强推】阴森冷冽的恐怖独奏钢琴＋诡异高音共鸣，极贴《返校》《港诡实录》中式民俗惊悚，与 A1/C1 同为钢琴无缝过渡"),
        ("B2", "B2_心跳脉冲悬疑紧逼_KevinMacLeod_Nerves.mp3", "Kevin MacLeod · Nerves", "低沉铜管与紧绷心跳节拍步步逼近，惊悚悬疑电影感强，压迫感层层递进"),
        ("B3", "B3_暗黑机械低频追逐_KevinMacLeod_ControlledChaos.mp3", "Kevin MacLeod · Controlled Chaos", "暗黑压抑的低频脉冲与急促打击乐，节奏感强，适合 99 级与 33 路高能追逐"),
        ("B4", "B4_诡异八音盒与大提琴_KevinMacLeod_DarkestChild.mp3", "Kevin MacLeod · Darkest Child", "【强推】空灵诡异的钢片琴/八音盒＋深沉大提琴，旧唐楼/阿豪怨灵的东方式诡谲感极绝"),
        ("B5", "B5_老鬼片走音恐怖钢琴_KevinMacLeod_ClassicHorror1.mp3", "Kevin MacLeod · Classic Horror 1", "纯正老式恐怖片走音钢琴独奏，不靠大鼓堆砌，单靠音色就能起鸡皮疙瘩"),
        ("B6", "B6_压迫步进惊悚追逐_KevinMacLeod_TheDescent.mp3", "Kevin MacLeod · The Descent", "【强推】紧绷步进弦乐＋沉重电影鼓点，强节奏推进且毫无美式漫威英雄味，贯穿中后段极稳"),
        ("B7", "B7_暗潮涌动纯悬疑弦乐_KevinMacLeod_UnseenHorrors.mp3", "Kevin MacLeod · Unseen Horrors", "高音幽灵弦乐＋缓慢爬升的不安氛围，适合压低铺底让粤语对白和实录音效当主角"),
        ("B8", "B8_深邃暗黑阴霾压迫_Mixkit_DarkShadows.mp3", "Mixkit · Dark Shadows", "极重工业暗黑恐惧音景＋高频鬼魅尖啸，恐怖压迫感最重"),
    ],
    "C": [
        ("C1", "C1_极简痛心独奏钢琴_KevinMacLeod_Heartbreaking.mp3", "Kevin MacLeod · Heartbreaking", "【强推】极简晶莹、一秒破防的悲伤独奏钢琴，接在「阿豪呢？」后催泪效果极佳"),
        ("C2", "C2_港片遗憾告别弦乐_KevinMacLeod_Bittersweet.mp3", "Kevin MacLeod · Bittersweet", "低沉哀伤大提琴＋克制钢琴，老港片悲剧收尾与破晓叹息的质感"),
        ("C3", "C3_静谧夜空余韵钢琴_Mixkit_StaringAtTheNightSky.mp3", "Mixkit · Staring at the Night Sky", "安静空灵的夜色钢琴与微光铺底，适合克制留白的片尾书挡"),
        ("C4", "C4_沉重哀悼黎明微光_KevinMacLeod_AwaitingReturn.mp3", "Kevin MacLeod · Awaiting Return", "朴素沉重的哀悼慢钢琴，不煽情但后劲很深"),
        ("C5", "C5_哀伤缓拍钢琴余韵_Mixkit_SilentDescent.mp3", "Mixkit · Silent Descent", "温柔悲凉的慢板独奏钢琴，娓娓道来式的收束感"),
    ],
}


def main() -> None:
    PACK_DIR.mkdir(parents=True, exist_ok=True)

    # Extract 5s clean preview MP4 of CC-BY Hong Kong Cantonese Opera stage performance
    opera_prev = PACK_DIR / "D1_粤剧舞台实拍候选_CCBY_凤阁恩仇未了情.mp4"
    if OPERA_WEBM.exists() and not opera_prev.exists():
        subprocess.run(
            [
                str(FFMPEG), "-y", "-hide_banner", "-loglevel", "error",
                "-ss", "28", "-t", "5.0", "-i", str(OPERA_WEBM),
                "-an", "-c:v", "h264_nvenc", "-rc", "constqp", "-qp", "19", "-bf", "0", "-pix_fmt", "yuv420p",
                str(opera_prev),
            ],
            check=True,
        )
        print("OK  opera PiP preview ->", opera_prev.name)

    def render_cards(group_key: str, group_title: str, group_note: str) -> str:
        rows = []
        for code, fname, meta, desc in TRACKS[group_key]:
            rows.append(f"""
            <div class="card" data-group="{group_key}" data-code="{code}">
              <div class="card-head">
                <label class="pick"><input type="radio" name="grp_{group_key}" value="{code}"> <span class="code">{code}</span></label>
                <span class="meta">{meta}</span>
              </div>
              <div class="desc">{desc}</div>
              <audio controls preload="none" src="{fname}"></audio>
            </div>""")
        return f"""
        <section>
          <h2>{group_title}</h2>
          <p class="note">{group_note}</p>
          <div class="grid">{''.join(rows)}</div>
        </section>"""

    sections_html = (
        render_cards("A", "段落 A：开场温情日常（00–12s｜港珠澳大桥、新福利投币、拍照约定）", "6 首风格各异的真人原声开场，对比柔和钢琴、温暖吉他、港澳度假爵士、老港片爵士")
        + render_cards("B", "段落 B：核心惊悚 & 追逐主干（12–51s｜入夜、猫眼、地标、99级追逐、33路高潮）", "8 首纯正恐怖/惊悚悬疑真人曲（已剔除美式英雄风与卡通鬼屋风），建议选 1 首贯通主干，中间「八仙饭店」自然切入真实 78 转粤剧《蝴蝶梦》")
        + render_cards("C", "段落 C：终章泪点收束（51–59.5s｜静默 →「阿豪呢？」→ 破晓片名 → 菜農子弟）", "5 首克制催泪的真人原声钢琴/大提琴收尾")
    )

    html = """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<title>《澳诡实录》V7 真人 BGM 候选试听面板（全零 AI）</title>
<style>
  body { margin:0; padding:28px 36px 96px; background:#0b110f; color:#efe7d6; font-family:'Microsoft YaHei',sans-serif; }
  h1 { margin:0 0 8px; color:#f7df9d; font-size:28px; }
  .sub { color:#b7c2b9; margin:0 0 22px; font-size:14px; line-height:1.6; }
  .presets { display:flex; flex-wrap:wrap; gap:12px; margin-bottom:28px; }
  .preset { background:#14211c; border:1px solid #445a4e; border-radius:8px; padding:12px 16px; cursor:pointer; flex:1; min-width:260px; }
  .preset:hover { border-color:#e8be66; background:#192a24; }
  .preset b { color:#f8df9c; display:block; margin-bottom:4px; font-size:15px; }
  .preset span { color:#c2cdc5; font-size:13px; }
  section { margin-top:26px; }
  h2 { color:#f5dc99; font-size:20px; border-left:4px solid #e5b75a; padding-left:10px; margin:0 0 6px; }
  .note { color:#9eb0a5; font-size:13px; margin:0 0 14px; }
  .grid { display:grid; grid-template-columns:repeat(auto-fill, minmax(360px, 1fr)); gap:14px; }
  .card { background:#111b17; border:1px solid #2b3d34; border-radius:8px; padding:14px; }
  .card.selected { border-color:#f0c464; box-shadow:0 0 0 1px #f0c464; background:#172620; }
  .card-head { display:flex; justify-content:space-between; align-items:center; gap:8px; margin-bottom:6px; }
  .pick { cursor:pointer; display:flex; align-items:center; gap:6px; }
  .code { font-weight:700; color:#f7df9c; font-size:16px; }
  .meta { color:#95a79c; font-size:12px; }
  .desc { font-size:13px; color:#dfd6c4; line-height:1.5; margin-bottom:10px; min-height:38px; }
  audio { width:100%; height:36px; }
  .pip-box { display:flex; gap:18px; align-items:center; background:#111b17; border:1px solid #2b3d34; border-radius:8px; padding:14px; max-width:860px; }
  video { width:280px; border:2px solid #d9af58; border-radius:4px; }
  .bar { position:fixed; left:0; right:0; bottom:0; background:#0d1713ee; border-top:1px solid #3c5246; padding:12px 36px; display:flex; justify-content:space-between; align-items:center; }
  .sel-out { font-size:16px; color:#fae4a8; font-weight:700; }
  button { background:#d8a94c; color:#0b110f; border:none; border-radius:6px; padding:10px 20px; font-weight:700; font-size:14px; cursor:pointer; }
  button:hover { background:#efc468; }
</style></head><body>
<h1>《澳诡实录》V7 真人作曲 BGM 试听挑选面板（19 首 · 100% 零 AI）</h1>
<p class="sub">
  为彻底解决「曲风奇怪、中途突然跳转」问题：建议 <b>开场选 1 首（A） + 中后段惊悚/追逐只用 1 首主干贯通（B，靠音量起伏与真实预告片音效推进，不再中途乱跳曲）+ 结尾泪点选 1 首（C）</b>。<br>
  点播放会自动暂停其他音轨，挑好后直接告诉我编号（例如 <code>A1 + B1 + C1</code>），或者你也可以指定 B 段换两首搭配。
</p>

<div class="presets">
  <div class="preset" onclick="pickPreset('A1','B1','C1')">
    <b>推荐搭配 ①：全片钢琴一脉黑化（过渡最丝滑）</b>
    <span>A1 傍晚温柔钢琴 → B1 阴森恐怖钢琴 → C1 痛心独奏钢琴（同乐器零违和！）</span>
  </div>
  <div class="preset" onclick="pickPreset('A6','B4','C2')">
    <b>推荐搭配 ②：港风老城爵士 × 东方诡异八音盒</b>
    <span>A6 港风怀旧爵士 → B4 诡异八音盒与大提琴 → C2 港片遗憾大提琴</span>
  </div>
  <div class="preset" onclick="pickPreset('A4','B6','C5')">
    <b>推荐搭配 ③：阳光吉他反差 × 紧逼节奏惊悚大片</b>
    <span>A4 温暖原声吉他 → B6 步进惊悚弦乐鼓点（强节奏无英雄味）→ C5 哀伤缓拍钢琴</span>
  </div>
</div>

__SECTIONS__

<section>
  <h2>附：八仙饭店「粤剧图中图」实拍视频预览（CC BY 3.0）</h2>
  <p class="note">说明：游戏原声《蝴蝶梦》为 1930 年代纯音频 78 转唱片、公版库无对应录像；下方为 Wikimedia CC BY 3.0 授权的香港粤剧名伶（阮兆辉）真实舞台录像，可加复古胶片框做图中图配《蝴蝶梦》唱腔；如果你本地有想放的《蝴蝶梦》视频片段也可以直接发路径给我替换。</p>
  <div class="pip-box">
    <video controls muted loop src="D1_粤剧舞台实拍候选_CCBY_凤阁恩仇未了情.mp4"></video>
    <div class="desc">
      <b>香港真实粤剧舞台实拍（CC BY 3.0）</b><br>
      画面为深色舞台＋金色传统粤剧戏服与雉鸡尾，叠在八仙饭店旧肉铺右上角作复古画中画非常贴合氛围，且无版权风险。
    </div>
  </div>
</section>

<div class="bar">
  <div class="sel-out" id="selText">当前已选：请先点击每组单选框或上方推荐搭配</div>
  <button onclick="copyPick()">复制我的选择发给助手</button>
</div>

<script>
const audios = Array.from(document.querySelectorAll('audio'));
audios.forEach(a => a.addEventListener('play', () => {
  audios.forEach(o => { if (o !== a) o.pause(); });
}));
function updateText() {
  const a = document.querySelector('input[name="grp_A"]:checked')?.value || '未选A';
  const b = document.querySelector('input[name="grp_B"]:checked')?.value || '未选B';
  const c = document.querySelector('input[name="grp_C"]:checked')?.value || '未选C';
  document.querySelectorAll('.card').forEach(card => {
    const inp = card.querySelector('input');
    card.classList.toggle('selected', inp && inp.checked);
  });
  document.getElementById('selText').textContent = `当前已选：${a} + ${b} + ${c}`;
}
document.querySelectorAll('input[type="radio"]').forEach(r => r.addEventListener('change', updateText));
function pickPreset(a, b, c) {
  document.querySelector(`input[name="grp_A"][value="${a}"]`).checked = true;
  document.querySelector(`input[name="grp_B"][value="${b}"]`).checked = true;
  document.querySelector(`input[name="grp_C"][value="${c}"]`).checked = true;
  updateText();
}
function copyPick() {
  const txt = document.getElementById('selText').textContent.replace('当前已选：', '');
  navigator.clipboard?.writeText(txt);
  alert('已复制：' + txt + '（直接粘贴发给我就行！）');
}
</script></body></html>""".replace("__SECTIONS__", sections_html)

    out_html = PACK_DIR / "点我打开_BGM试听挑选面板.html"
    out_html.write_text(html, encoding="utf-8")
    print("OK  interactive audition board ->", out_html)


if __name__ == "__main__":
    main()
