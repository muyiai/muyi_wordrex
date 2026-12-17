"""管线入口：python run.py <step> [book_id ...]

steps: vendor [--images [book_id ...]] [--media [book_id ...]] [--refresh] | manifest | fetch | ocr | extract | normalize | qa | enrich | build | all
       illustrate [book_id ...]  离线绘制 Wordrex 插图和清单，无模型调用
       pronounce [book_id ...] [--dry-run] [--verify]  仅生成个人本机试用的 macOS 离线补读音频（out/local-audio/）
       forge text|audio [--limit N] [--dry-run]  生成词光没有的词条（见 tw/forge.py）
       publish [--local-preview] [book_id ...]  整理可分发包（out/publish/）或物理隔离的本机试用包（out/publish-local-preview/）
       verify-audio [--local-preview] [--dir PATH] [--json PATH] [book_id ...]  逐个解码验音并输出覆盖清单
       upload --env <环境ID> [--dry-run]  把 out/publish/ 里变化的文件传到云存储（拒绝本地补读音频）
"""
import json
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore", message="urllib3 v2 only supports OpenSSL")  # macOS 自带 Python 的 LibreSSL

from tw import build, enrich, extract, fetch, forge, manifest, normalize, ocr, pronunciation, publish, qa, vendor


def main(argv):
    if not argv:
        print(__doc__)
        return 1
    step, ids = argv[0], argv[1:]
    if step == "vendor":
        book_ids = [arg for arg in ids if not arg.startswith("--")]
        vendor.main(
            refresh="--refresh" in ids,
            media="--media" in ids,
            images="--images" in ids,
            book_ids=book_ids or None,
        )
    elif step == "illustrate":
        from tw import illustrations
        illustrations.main([x for x in ids if x != "--dry-run"], dry_run="--dry-run" in ids)
    elif step == "import-art":
        from tw import art_packs
        scenes_p = None
        bindings_p = None
        allow_unused = "--allow-unused" in ids
        i = 0
        while i < len(ids):
            if ids[i] == "--scenes" and i + 1 < len(ids):
                scenes_p = Path(ids[i + 1])
                i += 2
            elif ids[i] == "--bindings" and i + 1 < len(ids):
                bindings_p = Path(ids[i + 1])
                i += 2
            elif ids[i] == "--allow-unused":
                i += 1
            else:
                raise ValueError(f"未知 import-art 参数: {ids[i]}")
        res = art_packs.import_inbox(scenes_p, bindings_p, allow_unused=allow_unused)
        print("import-art:", json.dumps(res, ensure_ascii=False))
    elif step == "pronounce":
        book_ids = [arg for arg in ids if not arg.startswith("--")]
        pronunciation.pronounce_local(
            book_ids=book_ids or None,
            dry_run="--dry-run" in ids,
            verify="--verify" in ids,
        )
    elif step == "manifest":
        manifest.main(refresh="--refresh" in ids)
    elif step == "fetch":
        fetch.main(ids)
    elif step == "ocr":  # 扫描版的书（没有文字层）先识别，结果缓存起来
        ocr.main(ids)
    elif step == "extract":
        extract.main(ids)
    elif step == "normalize":
        normalize.main(ids)
    elif step == "qa":
        qa.main(ids)
    elif step == "enrich":
        enrich.main()
    elif step == "build":
        build.main()
    elif step == "forge":
        forge.main(ids)
    elif step == "publish":
        local_preview = "--local-preview" in ids
        book_ids = [arg for arg in ids if not arg.startswith("--")]
        publish.main(book_ids=book_ids or None, local_preview=local_preview)
    elif step == "verify-audio":
        local_preview = "--local-preview" in ids
        custom_dir = None
        json_out = None
        book_ids = []
        i = 0
        while i < len(ids):
            if ids[i] == "--dir" and i + 1 < len(ids):
                custom_dir = Path(ids[i + 1])
                i += 2
            elif ids[i] == "--json" and i + 1 < len(ids):
                json_out = Path(ids[i + 1])
                i += 2
            elif ids[i] == "--local-preview":
                i += 1
            else:
                book_ids.append(ids[i])
                i += 1
        target = custom_dir or (publish.PUBLISH_LOCAL_PREVIEW if local_preview else publish.PUBLISH)
        report = pronunciation.verify_publish(
            target,
            book_ids=book_ids or None,
            expect_local_preview=local_preview,
        )
        if json_out is not None:
            json_out.parent.mkdir(parents=True, exist_ok=True)
            json_out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        s = report["summary"]
        print(
            f"verify-audio [{report['mode']}]: ok={report['ok']} mp3={report['mp3_total_verified']} "
            f"(local={report['mp3_local_only_count']}) occ={s['occurrences_with_uk_us']}/{s['occurrences_total']} "
            f"(atlas={s['occurrences_atlas_uk_us']}, local={s['occurrences_local_uk_us']}, fallback={s['occurrences_text_fallback']}) "
            f"unique={s['unique_atlas_uk_us'] + s['unique_local_uk_us']}/{s['unique_word_ids_total']}"
        )
        if report["errors"]:
            for err in report["errors"][:20]:
                print(f"  ERROR: {err}")
            return 1
    elif step == "upload":
        if "--env" not in ids or ids.index("--env") + 1 >= len(ids):
            print("用法：python run.py upload --env <云开发环境ID> [--dry-run] [--full | --allow-subset]")
            return 1
        allow_subset = None
        if "--full" in ids and "--allow-subset" in ids:
            print("错误：--full 与 --allow-subset 不能同时指定")
            return 1
        if "--full" in ids:
            allow_subset = False
        elif "--allow-subset" in ids:
            allow_subset = True
        publish.upload(ids[ids.index("--env") + 1], dry_run="--dry-run" in ids, allow_subset=allow_subset)
    elif step == "all":  # 已下载的书从提取跑到打包
        extract.main(ids)
        normalize.main(ids)
        qa.main(ids)
        enrich.main()
        build.main()
    else:
        print(f"未知步骤: {step}\n{__doc__}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
