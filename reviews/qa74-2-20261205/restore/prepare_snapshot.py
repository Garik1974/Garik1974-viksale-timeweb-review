#!/usr/bin/env python3
"""Prepare a public, synthetic restore snapshot; never opens PHP, MySQL or a site.

The prepared bytes, not this optional generator, are the restore runtime input.
No historical/production database rows or media are reconstructed here.
"""
from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path
import zlib

from PIL import Image, __version__ as pillow_version, features

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "input/snapshot"
STAMP = "2026-12-05 00:00:00"
IDS = {"listing": 74201, "draft": 74202, "photo": 74203, "moderation": 74204,
       "owner": 74211, "staff": 74212, "category": 33002, "settlement": 33001}
TITLE = "QA742 prepared synthetic restore listing"
SOURCE_NAME = "74200000000000000000000000000001.webp"
PUBLIC_NAME = "74200000000000000000000000000002.webp"


def sha(body):
    return hashlib.sha256(body).hexdigest()


def png_fixture():
    # Exact pure PNG generator reused from pinned QA73 Board003 board_http.py.
    def chunk(tag, data):
        blob = tag + data
        return len(data).to_bytes(4, "big") + blob + (zlib.crc32(blob) & 0xFFFFFFFF).to_bytes(4, "big")
    size = 64
    header = size.to_bytes(4, "big") * 2 + bytes((8, 2, 0, 0, 0))
    pixels = b"".join(b"\x00" + bytes((40 + y, 65, 130)) * size for y in range(size))
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", zlib.compress(pixels)) + chunk(b"IEND", b"")


def string(value):
    return "CONVERT(X'" + value.encode("utf-8").hex() + "' USING utf8mb4)"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "media").mkdir(exist_ok=True)
    png = png_fixture()
    assert sha(png) == "76a3f0b38c3d540d1a46765fffadf62486016c7f223b3079ecaf95510d340026"
    image = Image.open(io.BytesIO(png)).convert("RGB")
    bodies = {"original.png": png}
    for name, quality in ((SOURCE_NAME, 90), (PUBLIC_NAME, 88)):
        buffer = io.BytesIO()
        image.save(buffer, format="WEBP", quality=quality, method=6, exact=True)
        bodies[name] = buffer.getvalue()
        assert bodies[name][:4] == b"RIFF" and bodies[name][8:12] == b"WEBP"
    for name, body in bodies.items():
        (OUT / "media" / name).write_bytes(body)

    draft = {"category_id": IDS["category"], "title": TITLE,
             "description": "Prepared synthetic state for a clean restore only.",
             "kind": "own", "cond": "used", "f": {}, "price": 100,
             "bargain": False, "multi": False, "qty": "", "photos": [{"id": IDS["photo"], "rot": 0}],
             "video": "", "videos": [], "contact": "chat", "consent": False,
             "autorenew": False, "placement": "", "location": "s33001"}
    custom = {"contact_method": "messages_only", "local_test": False,
              "pending_photos": [{"id": IDS["photo"], "rot": 0}], "images": []}
    def j(value):
        return string(json.dumps(value, ensure_ascii=False, separators=(",", ":")))
    a, d, p, m, o, s = (IDS[k] for k in ("listing", "draft", "photo", "moderation", "owner", "staff"))
    sql = f"""-- QA742 PREPARED SYNTHETIC SNAPSHOT. No working database was read or dumped.
-- Prepared before execution. These are fixture rows, not a reconstruction of historical QA73 rows.
-- All rows use exact source schema columns. Password markers are intentionally not usable hashes.
START TRANSACTION;
INSERT INTO ad_categories(id,parent_id,title,slug,is_active,level,path) VALUES
(33000,NULL,'Для дома и дачи','dlya-doma-i-dachi',1,0,'33000/'),
(33001,33000,'Растения','rasteniya',1,1,'33000/33001/'),
(33002,33001,'Комнатные растения','komnatnye-rasteniya',1,2,'33000/33001/33002/');
INSERT INTO geo_areas(id,kind,parent_id,region_code,name,name_show,name_norm) VALUES
(33000,'region',NULL,'99','QA742 Synthetic Region','QA742 Synthetic Region','qa742 synthetic region'),
(33001,'district',33000,'99','QA742 Synthetic District','QA742 Synthetic District','qa742 synthetic district');
INSERT INTO geo_settlements(id,name,name_norm,type_gar,type_short,level,region_code,region_name,region_norm,district_id,city_id,status,suggest_off)
VALUES(33001,'QA742 Synthetic Town','qa742 synthetic town','г','г',1,'99','QA742 Synthetic Region','qa742 synthetic region',33001,NULL,'active',0);
INSERT INTO user_accounts(id,email,password_hash,display_name,email_verified_at,is_active,seller_type,created_at,updated_at)
VALUES({o},'owner@qa742.invalid','!QA742_DISABLED_SYNTHETIC!','QA742 Synthetic Owner','{STAMP}',1,'private','{STAMP}','{STAMP}');
INSERT INTO users(id,username,email,password_hash,name,role,is_active,created_at,updated_at)
VALUES({s},'qa742_restore_staff','staff@qa742.invalid','!QA742_DISABLED_SYNTHETIC!','QA742 Synthetic Moderator','admin',0,'{STAMP}','{STAMP}');
INSERT INTO vs_admin_roles(admin_id,role) VALUES({s},'moderator');
INSERT INTO ads(id,user_account_id,category_id,title,slug,description,price,price_type,status,publish_at,expires_at,created_at,updated_at,custom_data,chat_only_private,settlement_id)
VALUES({a},{o},33002,{string(TITLE)},'qa742-prepared-synthetic-restore',{string(draft['description'])},100.00,'fixed','active','{STAMP}',NULL,'{STAMP}','{STAMP}',{j(custom)},1,33001);
INSERT INTO vs_addad_drafts(id,user_id,listing_id,kind,data,created_at,updated_at,create_nonce)
VALUES({d},{o},{a},'draft',{j(draft)},'{STAMP}','{STAMP}','74200000000000000000000000000003');
INSERT INTO vs_addad_creation_receipts(user_id,create_nonce,draft_id,created_at)
VALUES({o},'74200000000000000000000000000003',{d},'{STAMP}');
INSERT INTO vs_addad_photos(id,user_id,draft_id,upload_nonce,file,file_sha256,listing_id,created_at)
VALUES({p},{o},{d},'74200000000000000000000000000004','{SOURCE_NAME}','{sha(bodies[SOURCE_NAME])}',{a},'{STAMP}');
INSERT INTO ad_moderation(id,ad_id,moderator_id,action,reason,created_at)
VALUES({m},{a},{s},'approve','Prepared synthetic restore snapshot; no moderation HTTP action performed.','{STAMP}');
INSERT INTO vs_ad_review_photos(ad_id,moderation_id,photo_id,draft_id,owner_id,photo_position,source_rotation,source_sha256,file,file_sha256,created_at)
VALUES({a},{m},{p},{d},{o},1,0,'{sha(bodies[SOURCE_NAME])}','{PUBLIC_NAME}','{sha(bodies[PUBLIC_NAME])}','{STAMP}');
INSERT INTO vs_listing_ext(listing_id,user_id,seller_kind,limit_key,price_group,biz_group,launch_group,placement_source,first_published_at,updated_at)
VALUES({a},{o},'own','komnatnye-rasteniya','goods','goods','goods','free','{STAMP}','{STAMP}');
INSERT INTO vs_placement_quota(id,user_id,listing_id,profile_type,limit_key,biz_group,price_group,source,status,published_at,counts_until,created_at)
VALUES(74205,{o},{a},'private','komnatnye-rasteniya','goods','goods','free','used','{STAMP}','2027-01-04 00:00:00','{STAMP}');
COMMIT;
"""
    sql_bytes = sql.encode("utf-8")
    (OUT / "board-data.sql").write_bytes(sql_bytes)
    manifest = {
        "schema": "viksale.qa742.synthetic-snapshot/v1", "provenance": "PREPARED_LOCAL_SYNTHETIC_ONLY",
        "production_data_read": False, "historical_qa73_rows_reconstructed": False,
        "native_creation_or_moderation_reexecuted": False,
        "fixture_timestamp_utc": STAMP, "ids": IDS, "title": TITLE,
        "sql": {"path": "board-data.sql", "bytes": len(sql_bytes), "sha256": sha(sql_bytes)},
        "media": [{"path": "media/" + name, "bytes": len(body), "sha256": sha(body),
                   "role": "original_png" if name == "original.png" else "source_webp" if name == SOURCE_NAME else "approved_webp",
                   "storage_name": None if name == "original.png" else name,
                   "width": 64, "height": 64} for name, body in bodies.items()],
        "generator": {"png": "exact QA73 board_http.py::png_fixture algorithm", "pillow": pillow_version,
                      "webp": features.version("webp"), "source_quality": 90, "approved_quality": 88,
                      "runtime_regeneration_required": False, "native_image_encoder_claimed": False},
        "expected_counts": {"ads": 1, "vs_addad_drafts": 1, "vs_addad_photos": 1,
                            "ad_moderation": 1, "vs_ad_review_photos": 1, "vs_listing_ext": 1,
                            "vs_placement_quota": 1, "vs_addad_creation_receipts": 1},
        "limitations": ["Minimal published-listing restore fixture; not a whole working site backup",
                        "Prepared image bytes are independent synthetic data, not historical QA73 media",
                        "No reusable login sessions, usable identity passwords, external delivery or payments"]}
    (OUT / "SNAPSHOT.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps({"status": "PREPARED_SYNTHETIC", "sql_sha256": sha(sql_bytes),
                      "media_files": len(bodies), "pillow": pillow_version}))


if __name__ == "__main__":
    main()
