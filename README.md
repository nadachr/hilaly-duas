# hilaly-duas

ดุอาอ์ในแอป Hilaly ที่แอปโหลดไปใช้ได้โดยไม่ต้องออกแอปเวอร์ชันใหม่

แอปโหลด `duas.json` จาก `main` ไม่เกินวันละครั้ง แล้วใช้ชุดใหม่ตอนเปิดแอปครั้งถัดไป

## แก้ดุอาอ์

1. แก้ `duas.json` ในรูปแบบเดียวกับ `apps/mobile/assets/duas/duas.json` ในแอป
2. **เพิ่ม `version` ทีละ 1 ทุกครั้ง** แอปใช้ชุดนี้ก็ต่อเมื่อ `version` สูงกว่าชุดที่มีอยู่
3. ถ้าเนื้อหาใช้ของที่แอปรุ่นเก่ายังไม่มี (เช่น `moment` หรือ `scene` ใหม่) ใส่ `"minBuild": <build number>` แอปที่ build ต่ำกว่านี้จะใช้ชุดเดิมต่อ

## กฎที่แอปตรวจ (ไม่ผ่าน = แอปไม่ใช้ไฟล์นี้)

- ทุกบทต้องมี `id` ไม่ซ้ำ, `arabic`, และ `th` กับ `en` ที่มี `title`, `reading`, `meaning`
- `moment` ต้องเป็น `morning`, `midday`, `evening`, `night`, `adhan` หรือ `iftar` และแต่ละช่วงมีได้บทเดียว
- ต้องมีบทที่ `moment` เป็น `iftar` เสมอ
- `scene` เลือกได้จาก `iftar`, `masjid`, `morning`, `evening`, `sleep`, `heart`, `path` (ไม่รู้จัก = ใช้ภาพละศีลอด)

## ตรวจไฟล์

GitHub Action ตรวจ `duas.json` ทุกครั้งที่ push หรือเปิด pull request ด้วย `scripts/validate.py` โดยใช้กฎข้างบน และเช็กด้วยว่าเนื้อหาที่เปลี่ยนมีการเพิ่ม `version` แล้ว

ตรวจในเครื่องก่อน push ได้:

```sh
python3 scripts/validate.py duas.json
```

ถ้า push ตรงเข้า `main` ไฟล์จะขึ้นให้แอปโหลดทันที ก่อน Action ตรวจเสร็จ ถ้าอยากให้ตรวจก่อนขึ้นจริง ให้แก้ใน branch แล้วเปิด pull request
