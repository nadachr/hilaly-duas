"""ตรวจ duas.json ตามกฎเดียวกับที่แอป Hilaly ใช้ (DuaBook.fromJson)

ไฟล์ที่ไม่ผ่าน แอปจะไม่ใช้ทั้งชุด (เงียบ ๆ) — ตรวจที่นี่ก่อนให้รู้ตัว

    python3 scripts/validate.py duas.json [ไฟล์รุ่นก่อน]

ใส่ไฟล์รุ่นก่อนด้วย: เนื้อหาเปลี่ยนแต่ version ไม่เพิ่ม = ไม่ผ่าน (แอปจะไม่ใช้ชุดใหม่)
"""

import json
import sys

LANGUAGES = ["th", "en"]
TEXT_FIELDS = ["title", "reading", "meaning"]
MOMENTS = ["morning", "midday", "evening", "night", "adhan", "iftar"]
SCENES = ["iftar", "masjid", "morning", "evening", "sleep", "heart", "path"]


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
        return ["ทั้งไฟล์ต้องเป็น object { \"version\": …, \"duas\": [ … ] }"]

    version = book.get("version")
    if not is_int(version) or version < 1:
        errors.append("version ต้องเป็นจำนวนเต็มตั้งแต่ 1 ขึ้นไป")
    if "minBuild" in book and not is_int(book["minBuild"]):
        errors.append("minBuild ต้องเป็นจำนวนเต็ม (build number ของแอป)")

    duas = book.get("duas")
    if not isinstance(duas, list) or not duas:
        return errors + ["duas ต้องเป็น list และมีอย่างน้อยหนึ่งบท"]

    ids = {}
    moments = {}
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

        scene = dua.get("scene")
        if scene is not None and scene not in SCENES:
            errors.append(
                f'{where}: ไม่มีภาพ "{scene}" — ใช้ได้: {", ".join(SCENES)}'
            )

    if "iftar" not in moments:
        errors.append('ต้องมีบทที่ "moment": "iftar" (แจ้งเตือนละศีลอดใช้บทนี้)')
    return errors


def check_version_bump(book, previous):
    if not isinstance(previous, dict) or book == previous:
        return []
    before = previous.get("version")
    after = book.get("version")
    if is_int(before) and is_int(after) and after <= before:
        return [f"เนื้อหาเปลี่ยนแต่ version ไม่เพิ่ม ({before} → {after}) — แอปจะไม่ใช้ชุดนี้"]
    return []


def main(argv):
    if len(argv) not in (2, 3):
        print(__doc__)
        return 2
    try:
        book = load(argv[1])
    except (OSError, ValueError) as error:
        print(f"❌ อ่าน {argv[1]} ไม่ได้: {error}")
        return 1
    errors = check(book)
    if len(argv) == 3:
        try:
            errors += check_version_bump(book, load(argv[2]))
        except (OSError, ValueError):
            pass  # รุ่นก่อนอ่านไม่ได้ — ข้ามการเทียบ version
    if errors:
        for error in errors:
            print(f"❌ {error}")
        return 1
    print(f"✅ ผ่าน — version {book['version']}, {len(book['duas'])} บท")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
