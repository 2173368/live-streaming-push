# -*- coding: utf-8 -*-
"""
抖音直播伴侣推流码提取工具
用法:
  1) 打开直播伴侣,点「开始直播」,保持直播中
  2) 运行:python get_streamkey.py
脚本会自动找出有效推流地址,拆分成 OBS 需要的「服务器地址」和「推流码」。
仅用于获取你自己账号、自己机器上的推流信息。
"""
import os
import re
import glob
import time

# 只匹配带签名参数的完整推流地址(这才是真正能用的)
FULL_RE = re.compile(
    r'rtmp[s]?://[^\s\x00"\'\\]+/stream-\d+\?[^\s\x00"\'\\]*sign=[^\s\x00"\'\\]+'
)
EXPIRE_RE = re.compile(r'expire=(\d+)')

appdata = os.environ.get("APPDATA", "")
localapp = os.environ.get("LOCALAPPDATA", "")
roots = [
    os.path.join(appdata, "webcast_mate"),
    os.path.join(localapp, "webcast_mate"),
]

candidates = {}  # url -> mtime


def scan(path):
    try:
        with open(path, "rb") as f:
            text = f.read().decode("utf-8", errors="ignore")
    except Exception:
        return
    mtime = os.path.getmtime(path)
    for url in FULL_RE.findall(text):
        # 同一个 url 记录最新出现时间
        if url not in candidates or mtime > candidates[url]:
            candidates[url] = mtime


def main():
    print("正在扫描直播伴侣文件...\n")
    for root in roots:
        if not os.path.isdir(root):
            continue
        for path in glob.glob(os.path.join(root, "**", "*"), recursive=True):
            if os.path.isfile(path):
                scan(path)

    if not candidates:
        print("未找到有效推流地址。请确认直播伴侣正处于「直播中」状态,再重新运行。")
        return

    # 选文件修改时间最新的那条(即本次直播的)
    best = max(candidates.items(), key=lambda kv: kv[1])[0]

    # 拆分:最后一个 / 之前是服务器地址,之后是推流码
    idx = best.rfind("/")
    server = best[:idx + 1]
    key = best[idx + 1:]

    # 解析过期时间
    expire_txt = ""
    m = EXPIRE_RE.search(best)
    if m:
        ts = int(m.group(1))
        expire_txt = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(ts))
        remain = (ts - time.time()) / 3600

    print("=" * 60)
    print("找到有效推流信息,填进 OBS(服务选「自定义」):\n")
    print("【服务器地址】")
    print(f"  {server}\n")
    print("【推流码 / 串流密钥】")
    print(f"  {key}\n")
    print("=" * 60)
    if expire_txt:
        print(f"过期时间: {expire_txt}  (约 {remain:.1f} 小时后失效)")
    print("提示:OBS 推流前先关掉直播伴侣的推流,避免冲突。")


if __name__ == "__main__":
    main()
