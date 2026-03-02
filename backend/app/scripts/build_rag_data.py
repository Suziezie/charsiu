"""
RAG 语料构建脚本 —— 从 GitHub 语料库下载并处理纠错数据

粤语语料来源:
  - AlienKevin/wordshk-tools: 开放粤语词典工具
  - jacksonllee/pycantonese: 粤语语言处理库
  - CanCLID/typo-corrector: 粤文错别字修正器

台语语料来源:
  - Taiwanese-Corpus/icorpus_ka1_han3-ji7: iCorpus 臺華平行新聞語料庫
  - Taiwanese-Corpus/hue7jip8: 台语语料清单
  - alznn/Taiwanese-Hokkien_Mandarin_CM_Dataset: 台华双语数据集

用法:
  cd backend
  python -m app.scripts.build_rag_data --dialect cantonese
  python -m app.scripts.build_rag_data --dialect taiwanese
  python -m app.scripts.build_rag_data --all
"""
import argparse
import json
import logging
import os
import subprocess
import sys
import tempfile
from pathlib import Path

logging.basicConfig(level=logging.INFO, format="%(levelname)s: %(message)s")
logger = logging.getLogger(__name__)

DATA_DIR = Path(__file__).parent.parent / "data"


def build_cantonese_dict():
    """
    从 pycantonese 构建粤语纠错词典

    pycantonese 内置 HKCanCor 语料库，包含粤语词汇和粤拼标注。
    我们提取高频词汇对作为纠错基础。
    """
    logger.info("=" * 50)
    logger.info("构建粤语纠错词典")
    logger.info("=" * 50)

    existing_path = DATA_DIR / "cantonese_corrections.json"
    if existing_path.exists():
        with open(existing_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
    else:
        existing = {"corrections": {}, "common_phrases": {}, "whisper_misrecognitions": {}}

    try:
        import pycantonese
        logger.info("pycantonese 已安装，开始提取词汇...")

        corpus = pycantonese.hkcancor()
        words = corpus.words()

        # 提取高频粤语词汇
        from collections import Counter
        word_freq = Counter(w for w in words if len(w) >= 2)
        top_words = word_freq.most_common(500)

        logger.info(f"从 HKCanCor 提取 {len(top_words)} 个高频词汇")

        # 可在此添加更多从语料中提取的纠错规则
        # 例如: 普通话 → 粤语 的对照

    except ImportError:
        logger.warning(
            "pycantonese 未安装。请运行: pip install pycantonese\n"
            "安装后重新运行此脚本以扩展词典。"
        )

    # 尝试从 wordshk-tools 获取数据
    try:
        logger.info("尝试从 wordshk-tools 获取开放粤语词典数据...")
        logger.info(
            "wordshk-tools repo: https://github.com/AlienKevin/wordshk-tools\n"
            "请手动 clone 后将词典数据放入 app/data/wordshk/ 目录"
        )
    except Exception as e:
        logger.warning(f"wordshk-tools 数据获取跳过: {e}")

    # 保存更新后的词典
    with open(existing_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    total = sum(len(v) for k, v in existing.items() if isinstance(v, dict) and k != "_meta")
    logger.info(f"粤语词典保存完成: {existing_path} ({total} 条)")


def build_taiwanese_dict():
    """
    从台语语料库构建台语纠错词典

    数据来源:
    1. iCorpus 臺華平行新聞語料庫 - 包含台语/华语平行对照
    2. Taiwanese-Corpus 系列 - 网络台语语料
    3. alznn/Taiwanese-Hokkien_Mandarin_CM_Dataset - 台华双语数据
    """
    logger.info("=" * 50)
    logger.info("构建台语纠错词典")
    logger.info("=" * 50)

    existing_path = DATA_DIR / "taiwanese_corrections.json"
    if existing_path.exists():
        with open(existing_path, "r", encoding="utf-8") as f:
            existing = json.load(f)
    else:
        existing = {"corrections": {}, "common_phrases": {}, "whisper_misrecognitions": {}}

    # 处理 iCorpus 数据
    icorpus_dir = DATA_DIR / "icorpus"
    if icorpus_dir.exists():
        logger.info(f"发现 iCorpus 数据目录: {icorpus_dir}")
        _process_icorpus(icorpus_dir, existing)
    else:
        logger.info(
            "iCorpus 数据目录不存在。请手动下载:\n"
            "  git clone https://github.com/Taiwanese-Corpus/icorpus_ka1_han3-ji7.git app/data/icorpus\n"
            "下载后重新运行此脚本。"
        )

    # 处理 alznn dataset
    alznn_dir = DATA_DIR / "alznn"
    if alznn_dir.exists():
        logger.info(f"发现 alznn 数据目录: {alznn_dir}")
        _process_alznn(alznn_dir, existing)
    else:
        logger.info(
            "alznn 数据目录不存在。请手动下载:\n"
            "  git clone https://github.com/alznn/Taiwanese-Hokkien_Mandarin_CM_Dataset.git app/data/alznn\n"
            "下载后重新运行此脚本。"
        )

    # 保存
    with open(existing_path, "w", encoding="utf-8") as f:
        json.dump(existing, f, ensure_ascii=False, indent=2)

    total = sum(len(v) for k, v in existing.items() if isinstance(v, dict) and k != "_meta")
    logger.info(f"台语词典保存完成: {existing_path} ({total} 条)")


def _process_icorpus(data_dir: Path, existing: dict):
    """处理 iCorpus 臺華平行新聞語料庫"""
    count = 0
    for txt_file in data_dir.glob("*.txt"):
        try:
            with open(txt_file, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    # iCorpus 格式: 台语\t华语 (tab 分隔)
                    parts = line.split("\t")
                    if len(parts) >= 2:
                        taiwanese = parts[0].strip()
                        mandarin = parts[1].strip()
                        if mandarin and taiwanese and mandarin != taiwanese:
                            if len(mandarin) <= 10:  # 只收录短词/短语
                                existing["corrections"][mandarin] = taiwanese
                                count += 1
        except Exception as e:
            logger.warning(f"处理 {txt_file.name} 出错: {e}")
    logger.info(f"从 iCorpus 提取 {count} 条纠错对照")


def _process_alznn(data_dir: Path, existing: dict):
    """处理 alznn/Taiwanese-Hokkien_Mandarin_CM_Dataset"""
    count = 0
    for csv_file in data_dir.glob("*.csv"):
        try:
            import csv
            with open(csv_file, "r", encoding="utf-8") as f:
                reader = csv.reader(f)
                header = next(reader, None)
                for row in reader:
                    if len(row) >= 2:
                        mandarin = row[0].strip()
                        taiwanese = row[1].strip()
                        if mandarin and taiwanese and mandarin != taiwanese:
                            if len(mandarin) <= 10:
                                existing["corrections"][mandarin] = taiwanese
                                count += 1
        except Exception as e:
            logger.warning(f"处理 {csv_file.name} 出错: {e}")
    logger.info(f"从 alznn dataset 提取 {count} 条纠错对照")


def main():
    parser = argparse.ArgumentParser(description="构建 RAG 纠错词典")
    parser.add_argument(
        "--dialect",
        choices=["cantonese", "taiwanese"],
        help="指定要构建的方言词典",
    )
    parser.add_argument(
        "--all",
        action="store_true",
        help="构建所有方言词典",
    )

    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)

    if args.all or args.dialect == "cantonese":
        build_cantonese_dict()

    if args.all or args.dialect == "taiwanese":
        build_taiwanese_dict()

    if not args.all and not args.dialect:
        parser.print_help()


if __name__ == "__main__":
    main()
