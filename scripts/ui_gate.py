"""Offline, staged design provenance checks. Never fetch a URL or execute project content."""
from __future__ import annotations

from datetime import datetime, timezone
from html.parser import HTMLParser
import json
from pathlib import Path
import re
import struct
import subprocess
import sys
from urllib.parse import urlsplit

SOURCES = "UI-SOURCES.json"
SKILL = "UI-SKILL.json"
DESIGN = "UI-DESIGN.json"
REVIEW = "UI-RESULTS.json"
DOMAINS = ("ux", "style", "color", "typography", "product", "web", "icons")


def require(test, message):
    if not test:
        raise ValueError(message)


def fields(obj, keys, label):
    for key in keys.split():
        text = obj.get(key)
        require(isinstance(text, str) and text.strip().lower() not in {
            "", "-", "...", "todo", "tbd", "n/a", "待定", "待补", "略", "未查看", "待确认"
        }, f"{label} 缺 {key}")


def index(rows, label):
    require(isinstance(rows, list) and rows, label + " 缺记录")
    result = {}
    for row in rows:
        fields(row, "id", label)
        name = row["id"]
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,64}", name) and name not in result,
                label + " 需要唯一英文或数字编号")
        result[name] = row
    return result


class Markers(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids = set()

    def handle_starttag(self, tag, attrs):
        if tag not in {"script", "style", "meta", "link", "template"}:
            self.ids.update((dict(attrs).get("data-ui") or "").split())


def picture(path):
    with path.open("rb") as f:
        header = f.read(32)
        f.seek(-12, 2)
        tail = f.read()
    if header.startswith(b"\x89PNG\r\n\x1a\n") and header[12:16] == b"IHDR":
        return min(struct.unpack(">II", header[16:24])) > 0 and b"IEND" in tail
    if header.startswith(b"\xff\xd8\xff"):
        return tail.endswith(b"\xff\xd9")
    return header.startswith(b"RIFF") and header[8:12] == b"WEBP" and path.stat().st_size > 32


class Review:
    def __init__(self, base, api):
        self.base = base
        self.api = api
        self.files = {}

    def bind(self, name):
        path = self.api.local(self.base, name)
        require(self.api.present(path), "缺 " + name)
        self.files[name] = self.api.digest(path)
        return path

    def proof(self, name, image_only=False):
        require(name.startswith("proof/") or image_only, "查看证据应放在 proof/ 下")
        path = self.bind(name)
        if not image_only and path.suffix.lower() == ".md":
            note = path.read_text(encoding="utf-8").strip()
            require(len(note) >= 30 and "\n" in note, "缺可复核的查看笔记")
        else:
            require(path.stat().st_size >= 32 and picture(path), "请提供 PNG/JPEG/WebP 界面截图")
        return self.files[name]

    def sources(self):
        data = self.api.read(self.bind(SOURCES))
        fields(data, "audience task device constraints", SOURCES)
        refs = index(data["references"], SOURCES)
        seen, products, sites = set(), set(), set()
        last_product = None
        for key, row in refs.items():
            fields(row, "role name url screen action response method viewed_at locator proof fit limitation", key)
            role = row["role"]
            require(role in ("product", "design"), "参考须为产品界面或设计案例")
            require(row["method"] in ("live", "screenshot", "demo"), "摘要、营销页或登录墙不能作为查看记录")
            when = datetime.fromisoformat(row["viewed_at"].replace("Z", "+00:00"))
            require(when.tzinfo and when <= datetime.now(timezone.utc), "查看时间需带时区且不能在未来")
            link = urlsplit(row["url"])
            if link.scheme == "local":
                fields(row, "offline_reason", key)
                require(link.netloc == "authorized" and link.path.strip("/") and
                        not row["proof"].lower().endswith(".md"), "离线须有获准的本地图片及来源")
            else:
                require(link.scheme == "https" and link.hostname and not link.username and
                        link.path.strip("/") and not re.search(r"/(login|signin|search)(/|$)", link.path, re.I),
                        "请提供具体案例或操作页的 HTTPS 链接")
            fingerprint = self.proof(row["proof"])
            require(fingerprint not in seen, "不能以重复证据充当多个案例")
            seen.add(fingerprint)
            if role == "product":
                require(not sites, "先研究同类操作界面，再整理设计案例")
                last_product = max(when, last_product or when)
                products.add(row["name"].strip().casefold())
            else:
                require(last_product and when >= last_product, "须先实际查看产品，再查看设计站案例")
                sites.add(row["url"])
        require(products and sites, "需有与本项目相关的真实操作界面和具体设计案例")
        return refs

    def search(self, query, domain):
        self.sources()
        require(domain in DOMAINS, "未知 UI 检索领域")
        require(isinstance(query, str) and query.strip(), "需要检索关键词 --query")
        script = Path(__file__).resolve().parents[1]/"skills/ui-ux-pro-max/scripts/search.py"
        require(script.is_file(), "缺少已安装的 ui-ux-pro-max")
        proc = subprocess.run([sys.executable, "-E", "-s", "-B", "-X", "utf8", script, query,
                               "--domain", domain, "-n", "5", "--json"], timeout=20, cwd=script.parent,
                              capture_output=True, check=True, encoding="utf-8")
        output = json.loads(proc.stdout)
        require(output.get("results"), "本地检索无命中，请换词后重试")
        output["view_records"] = self.files
        output["searched_at"] = datetime.now(timezone.utc).isoformat()
        self.api.atomic(self.base/SKILL, self.api.encode(output))
        return output["results"]

    def design(self, prototype=True):
        refs = self.sources()
        viewed = self.files.copy()
        skill = self.api.read(self.bind(SKILL))
        require(skill.get("view_records") == viewed, "查看记录或证据已变，请重新 ui-search")
        fields(skill, "domain query searched_at file", SKILL)
        require(skill["domain"] in DOMAINS and isinstance(skill["results"], list) and skill["results"],
                "缺有效本地检索结果，请重新 ui-search")
        data = self.api.read(self.bind(DESIGN))
        fields(data, "hierarchy typography spacing feedback recovery accessibility", DESIGN)
        choices = index(data["choices"], DESIGN)
        ac = self.api.AC.findall(self.api.local(self.base, "SPEC.md").read_text(encoding="utf-8"))
        used = set()
        for key, row in choices.items():
            fields(row, "page ac adopt reject original why", key)
            require(row["ac"] in ac, "借鉴决定须对应 SPEC 中的验收项")
            require(isinstance(row["refs"], list) and row["refs"] and set(row["refs"]) <= refs.keys(),
                    "关联来源编号无效")
            used.update(row["refs"])
            number = row.get("skill_index")
            require(type(number) is int and 0 <= number < len(skill["results"]), "须关联本地检索结果行号")
        require(used == refs.keys(), "所有参考都要说明采用或舍弃原因")
        if prototype:
            parser = Markers()
            parser.feed(self.api.local(self.base, "prototypes/index.html").read_text(encoding="utf-8"))
            require(choices.keys() <= parser.ids, "原型缺少对应决定的 data-ui 标记")
        return choices

    def results(self, state):
        choices = self.design()
        source_images = set(self.files.values())
        approved = state["decisions"].get("prototype", {}).get("hashes", {})
        for name in ("DESIGN.md", "prototypes/index.html"):
            self.bind(name)
        require(approved == self.files, "原型或调研未确认或已变化")
        review = self.api.read(self.bind(REVIEW))
        fields(review, "visual usability version environment", REVIEW)
        rows = index(review["results"], REVIEW)
        require(rows.keys() == choices.keys(), "落实记录必须逐条对应设计决定")
        for key, row in rows.items():
            fields(row, "implementation steps observed screenshot status", key)
            require(row["status"] == "passed", "尚有未落实或未复验的设计决定")
            require(self.proof(row["screenshot"], True) not in source_images, "参考图不能代替实际界面截图")
        require(state.get("screenshot") in [r["screenshot"] for r in rows.values()], "主截图未关联到落实记录")
        return self.files
