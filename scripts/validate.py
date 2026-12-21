"""ตรวจ duas.json และภาพใน scenes/ ตามกฎเดียวกับที่แอป Hilaly ใช้ (DuaBook.fromJson, DuaFeed)

ไฟล์ที่ไม่ผ่าน แอปจะไม่ใช้ทั้งชุด (เงียบ ๆ) — ตรวจที่นี่ก่อนให้รู้ตัว

    python3 scripts/validate.py duas.json [ไฟล์รุ่นก่อน] [--scenes-changed]

ใส่ไฟล์รุ่นก่อนด้วย: เนื้อหาเปลี่ยนแต่ version ไม่เพิ่ม = ไม่ผ่าน (แอปจะไม่ใช้ชุดใหม่)
--scenes-changed: ภาพใน scenes/ เปลี่ยน — ต้องเพิ่ม version เหมือนกัน (แอปโหลดภาพเฉพาะตอนเจอ version ใหม่)
"""

import json
import os
import re
import sys
import xml.etree.ElementTree as ET

LANGUAGES = ["th", "en"]
TEXT_FIELDS = ["title", "reading", "meaning"]
MOMENTS = ["morning", "midday", "evening", "night", "adhan", "iftar"]

# สีประจำหมวด — ตรงกับ parseHexColor ในแอป
COLOR = re.compile(r"^#([0-9a-fA-F]{6}|[0-9a-fA-F]{8})$")

# ภาพ — ตรงกับ DuaFeed ในแอป
SCENE_NAME = re.compile(r"^[A-Za-z0-9_-]+$")
MAX_SCENE_BYTES = 256 * 1024
SCENE_RATIO = 1.9
# flutter_svg ไม่วาด หรือไม่ควรอยู่ในภาพ — ส่วนนั้นจะหายไปเฉย ๆ
FORBIDDEN = {
    "filter": "blur/เงา/filter (flutter_svg ไม่วาด — ใช้ radial gradient แทน)",
    "image": "รูปฝัง (ให้เป็น vector ทั้งหมด)",
    "text": "ตัวอักษร (แปลงเป็น outline ก่อน)",
    "foreignObject": "foreignObject",
    "script": "script",
    "style": "<style> (ใส่สีเป็น attribute ของแต่ละชิ้นแทน)",
}


def load(path):
    with open(path, encoding="utf-8") as file:
        return json.load(file)


def is_int(value):
    return isinstance(value, int) and not isinstance(value, bool)


def is_text(value):
    return isinstance(value, str) and value.strip() != ""


def check(book):
    errors = []
    if not isinstance(book, dict):
        return ["ทั้งไฟล์ต้องเป็น object { \"version\": …, \"duas\": [ … ] }"], {}

    version = book.get("version")
    if not is_int(version) or version < 1:
        errors.append("version ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    if "minBuild" in book and not is_int(book["minBuild"]):
        errors.append("minBuild ต้องเป็นจำนวนเต็ม (build number ของแอป)")

    duas = book.get("duas")
    if not isinstance(duas, list) or not duas:
        return errors + ["duas ต้องเป็น list และมีอย่างน้อยหนึ่งบท"], {}

    category_ids = check_categories(book.get("categories"), errors)

    ids = {}
    moments = {}
    scenes = {}
    for index, dua in enumerate(duas):
        where = f"บทที่ {index + 1}"
        if not isinstance(dua, dict):
            errors.append(f"{where}: ต้องเป็น object")
            continue
        dua_id = dua.get("id")
        if not is_text(dua_id):
            errors.append(f"{where}: ไม่มี id")
        else:
            where = f'{where} ("{dua_id}")'
            if dua_id in ids:
                errors.append(f"{where}: id ซ้ำกับบทที่ {ids[dua_id]}")
            ids.setdefault(dua_id, index + 1)

        if not is_text(dua.get("arabic")):
            errors.append(f"{where}: ไม่มี arabic")

        for language in LANGUAGES:
            text = dua.get(language)
            if not isinstance(text, dict):
                errors.append(f"{where}: ไม่มีข้อความภาษา {language}")
                continue
            for field in TEXT_FIELDS:
                if not is_text(text.get(field)):
                    errors.append(f"{where}: ไม่มี {language}.{field}")

        moment = dua.get("moment")
        if moment is not None:
            if moment not in MOMENTS:
                errors.append(
                    f'{where}: ไม่มีช่วงเวลา "{moment}" — ใช้ได้: {", ".join(MOMENTS)}'
                )
            elif moment in moments:
                errors.append(
                    f'{where}: ช่วง "{moment}" มีบทที่ {moments[moment]} แล้ว (ช่วงละบทเดียว)'
                )
            else:
                moments[moment] = index + 1

        category = dua.get("category")
        if category is not None and category not in category_ids:
            errors.append(f'{where}: ไม่มีหมวด "{category}" ใน categories')

        scene = dua.get("scene")
        if scene is not None:
            if not isinstance(scene, str) or not SCENE_NAME.match(scene):
                errors.append(
                    f'{where}: ชื่อภาพ "{scene}" ใช้ได้แค่ตัวอักษรอังกฤษ ตัวเลข - _'
                )
            else:
                scenes.setdefault(scene, where)

    if "iftar" not in moments:
        errors.append('ต้องมีบทที่ "moment": "iftar" (แจ้งเตือนละศีลอดใช้บทนี้)')
    return errors, scenes


def check_categories(categories, errors):
    """หมวด (ไม่ใส่ก็ได้) — คืน id ของหมวดทั้งหมด"""
    if categories is None:
        return set()
    if not isinstance(categories, list):
        errors.append("categories ต้องเป็น list")
        return set()
    ids = set()
    for index, category in enumerate(categories):
        where = f"หมวดที่ {index + 1}"
        if not isinstance(category, dict) or not is_text(category.get("id")):
            errors.append(f"{where}: ไม่มี id")
            continue
        where = f'{where} ("{category["id"]}")'
        if category["id"] in ids:
            errors.append(f"{where}: id ซ้ำ")
        ids.add(category["id"])
        for language in LANGUAGES:
            if not is_text(category.get(language)):
                errors.append(f"{where}: ไม่มีชื่อภาษา {language}")
        color = category.get("color")
        if color is not None and not (
            isinstance(color, str) and COLOR.match(color)
        ):
            errors.append(f'{where}: สี "{color}" ต้องเป็น #RRGGBB หรือ #AARRGGBB')
    return ids


def local_name(tag):
    return tag.rsplit("}", 1)[-1]


def check_scene(path, name):
    """ภาพหนึ่งไฟล์ — คืนรายการปัญหา"""
    where = f"scenes/{name}.svg"
    if not os.path.isfile(path):
        return [f"{where}: ไม่มีไฟล์"]
    if os.path.getsize(path) > MAX_SCENE_BYTES:
        return [f"{where}: ใหญ่เกิน {MAX_SCENE_BYTES // 1024} KB"]
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError as error:
        return [f"{where}: อ่านเป็น SVG ไม่ได้ ({error})"]
    if local_name(root.tag) != "svg":
        return [f"{where}: ไม่ใช่ไฟล์ SVG"]

    errors = []
    view_box = root.get("viewBox")
    try:
        if view_box:
            _, _, width, height = (float(v) for v in re.split(r"[\s,]+", view_box.strip()))
        else:
            width = float(re.sub(r"px$", "", root.get("width", "")))
            height = float(re.sub(r"px$", "", root.get("height", "")))
        ratio = width / height
        if abs(ratio - SCENE_RATIO) > 0.01:
            errors.append(
                f"{where}: สัดส่วน {width:g}×{height:g} = {ratio:.2f}:1 ต้องเป็น {SCENE_RATIO}:1 (เช่น 760×400)"
            )
    except (ValueError, ZeroDivisionError):
        errors.append(f"{where}: ไม่มี viewBox หรือ width/height ที่อ่านได้")

    found = set()
    for element in root.iter():
        tag = local_name(element.tag)
        if tag.startswith("fe"):
            tag = "filter"
        if tag in FORBIDDEN:
            found.add(tag)
        if "filter" in element.attrib:
            found.add("filter")
    for tag in sorted(found):
        errors.append(f"{where}: มี{FORBIDDEN[tag]}")
    return errors


def check_scenes(book_path, scenes):
    """ทุกภาพที่บทต่าง ๆ ใช้ — คืน (ปัญหา, คำเตือน)"""
    folder = os.path.join(os.path.dirname(os.path.abspath(book_path)), "scenes")
    errors = []
    for name in sorted(scenes):
        errors += check_scene(os.path.join(folder, f"{name}.svg"), name)
    warnings = []
    if os.path.isdir(folder):
        for file in sorted(os.listdir(folder)):
            if file.endswith(".svg") and file[:-4] not in scenes:
                warnings.append(f"scenes/{file}: ไม่มีบทไหนใช้ภาพนี้")
    return errors, warnings


def check_version_bump(book, previous, scenes_changed=False):
    if not isinstance(previous, dict) or (book == previous and not scenes_changed):
        return []
    before = previous.get("version")
    after = book.get("version")
    if is_int(before) and is_int(after) and after <= before:
        what = "เนื้อหาหรือภาพ" if scenes_changed else "เนื้อหา"
        return [f"{what}เปลี่ยนแต่ version ไม่เพิ่ม ({before} → {after}) — แอปจะไม่ใช้ชุดนี้"]
    return []


def main(argv):
    scenes_changed = "--scenes-changed" in argv
    args = [arg for arg in argv[1:] if arg != "--scenes-changed"]
    if len(args) not in (1, 2):
        print(__doc__)
        return 2
    try:
        book = load(args[0])
    except (OSError, ValueError) as error:
        print(f"❌ อ่าน {args[0]} ไม่ได้: {error}")
        return 1
    errors, scenes = check(book)
    scene_errors, warnings = check_scenes(args[0], scenes)
    errors += scene_errors
    if len(args) == 2:
        try:
            errors += check_version_bump(book, load(args[1]), scenes_changed)
        except (OSError, ValueError):
            pass  # รุ่นก่อนอ่านไม่ได้ — ข้ามการเทียบ version
    for warning in warnings:
        print(f"⚠️  {warning}")
    if errors:
        for error in errors:
            print(f"❌ {error}")
        return 1
    print(f"✅ ผ่าน — version {book['version']}, {len(book['duas'])} บท, {len(scenes)} ภาพ")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
