"""
数据迁移脚本 - 将旧目录结构迁移到unified结构

将 data/baostock/, data/hk_stock/, data/us_stock/ 迁移到 data/unified/ 结构。

Usage:
    # 干运行（检查会做什么，不实际迁移）
    python scripts/migrate_to_unified.py --dry-run

    # 执行迁移（保留旧文件）
    python scripts/migrate_to_unified.py

    # 执行迁移并删除旧文件
    python scripts/migrate_to_unified.py --cleanup
"""

import sys
import logging
from pathlib import Path
from datetime import datetime
import shutil

# 添加项目根目录到路径
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from stock_trading_system.data.unified_crawler import MarketType

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(),
        logging.FileHandler('data_migration.log')
    ]
)
logger = logging.getLogger(__name__)


class DataMigrator:
    """数据迁移器"""

    def __init__(self, project_root: Path, dry_run: bool = False):
        """
        初始化迁移器

        Args:
            project_root: 项目根目录
            dry_run: 是否为干运行（不实际复制文件）
        """
        self.project_root = project_root
        self.dry_run = dry_run
        self.data_dir = project_root / 'data'
        self.unified_dir = self.data_dir / 'unified'

        # 迁移映射
        self.migrations = [
            {
                'source': self.data_dir / 'baostock',
                'target': self.unified_dir / 'a_stock' / 'daily',
                'market': MarketType.A_SHARE,
                'name': 'A股 (Baostock)'
            },
            {
                'source': self.data_dir / 'hk_stock',
                'target': self.unified_dir / 'hk_stock' / 'daily',
                'market': MarketType.HK_STOCK,
                'name': '港股'
            },
            {
                'source': self.data_dir / 'us_stock',
                'target': self.unified_dir / 'us_stock' / 'daily',
                'market': MarketType.US_STOCK,
                'name': '美股'
            }
        ]

        # 统计信息
        self.stats = {
            'total_files': 0,
            'copied': 0,
            'skipped': 0,
            'failed': 0,
            'deleted': 0
        }

    def check_source_exists(self) -> list:
        """检查哪些源目录存在"""
        existing = []
        for migration in self.migrations:
            if migration['source'].exists():
                existing.append(migration)
        return existing

    def migrate_file(self, source_file: Path, target_file: Path) -> bool:
        """
        迁移单个文件

        Args:
            source_file: 源文件路径
            target_file: 目标文件路径

        Returns:
            bool: 是否成功
        """
        try:
            # 检查目标文件是否已存在
            if target_file.exists():
                logger.debug(f"目标文件已存在，跳过: {target_file.name}")
                self.stats['skipped'] += 1
                return True

            if self.dry_run:
                logger.info(f"[DRY RUN] 将复制: {source_file.name} -> {target_file}")
                self.stats['copied'] += 1
                return True

            # 创建目标目录
            target_file.parent.mkdir(parents=True, exist_ok=True)

            # 复制文件
            shutil.copy2(source_file, target_file)
            logger.debug(f"已复制: {source_file.name} -> {target_file}")
            self.stats['copied'] += 1
            return True

        except Exception as e:
            logger.error(f"复制文件失败: {source_file} -> {target_file}, 错误: {e}")
            self.stats['failed'] += 1
            return False

    def validate_parquet_file(self, file_path: Path) -> bool:
        """
        验证Parquet文件是否有效

        Args:
            file_path: 文件路径

        Returns:
            bool: 是否有效
        """
        try:
            import pandas as pd
            df = pd.read_parquet(file_path)
            return not df.empty
        except Exception as e:
            logger.warning(f"文件验证失败: {file_path}, 错误: {e}")
            return False

    def migrate_market(self, migration: dict) -> dict:
        """
        迁移单个市场的数据

        Args:
            migration: 迁移配置

        Returns:
            dict: 迁移结果统计
        """
        source_dir = migration['source']
        target_dir = migration['target']
        market_name = migration['name']

        logger.info(f"\n处理 {market_name}:")
        logger.info(f"  源目录: {source_dir}")
        logger.info(f"  目标目录: {target_dir}")

        if not source_dir.exists():
            logger.info(f"  源目录不存在，跳过")
            return {'status': 'skipped', 'count': 0}

        # 获取所有parquet文件
        parquet_files = list(source_dir.glob('*.parquet'))
        logger.info(f"  发现 {len(parquet_files)} 个文件")

        if self.dry_run:
            logger.info(f"  [DRY RUN] 将迁移 {len(parquet_files)} 个文件")

        success_count = 0
        for source_file in parquet_files:
            # 构建目标文件路径
            target_file = target_dir / source_file.name

            # 迁移文件
            if self.migrate_file(source_file, target_file):
                success_count += 1

        return {
            'status': 'success',
            'count': len(parquet_files),
            'success': success_count
        }

    def cleanup_old_directories(self):
        """删除旧的源目录"""
        if self.dry_run:
            logger.info("\n[DRY RUN] 将删除以下目录:")
            for migration in self.migrations:
                if migration['source'].exists():
                    logger.info(f"  - {migration['source']}")
            return

        logger.info("\n开始清理旧目录...")

        for migration in self.migrations:
            source_dir = migration['source']
            if source_dir.exists():
                try:
                    shutil.rmtree(source_dir)
                    logger.info(f"已删除: {source_dir}")
                    self.stats['deleted'] += 1
                except Exception as e:
                    logger.error(f"删除失败: {source_dir}, 错误: {e}")

    def run(self, cleanup: bool = False):
        """
        执行迁移

        Args:
            cleanup: 是否删除旧目录
        """
        logger.info("=" * 70)
        logger.info("数据迁移工具 - 迁移到unified结构")
        logger.info("=" * 70)

        if self.dry_run:
            logger.info("模式: DRY RUN（干运行，不会实际修改文件）")
        else:
            logger.info("模式: 实际迁移")

        logger.info(f"项目根目录: {self.project_root}")
        logger.info(f"数据目录: {self.data_dir}")
        logger.info(f"统一目录: {self.unified_dir}")
        logger.info("=" * 70)

        # 检查源目录
        existing_migrations = self.check_source_exists()

        if not existing_migrations:
            logger.warning("\n未找到任何需要迁移的源目录")
            logger.info("以下目录不存在或为空:")
            for migration in self.migrations:
                logger.info(f"  - {migration['source']}")
            return

        logger.info(f"\n找到 {len(existing_migrations)} 个需要迁移的市场:")
        for migration in existing_migrations:
            file_count = len(list(migration['source'].glob('*.parquet')))
            logger.info(f"  - {migration['name']}: {file_count} 个文件")

        if self.dry_run:
            logger.info("\n开始检查迁移操作...")

        # 执行迁移
        results = {}
        for migration in existing_migrations:
            result = self.migrate_market(migration)
            results[migration['name']] = result
            self.stats['total_files'] += result.get('count', 0)

        # 打印结果
        logger.info("\n" + "=" * 70)
        logger.info("迁移完成！")
        logger.info("=" * 70)
        logger.info(f"总文件数: {self.stats['total_files']}")
        logger.info(f"成功: {self.stats['copied']}")
        logger.info(f"跳过: {self.stats['skipped']}")
        logger.info(f"失败: {self.stats['failed']}")

        if self.stats['total_files'] > 0:
            success_rate = self.stats['copied'] / self.stats['total_files'] * 100
            logger.info(f"成功率: {success_rate:.1f}%")

        # 清理旧目录
        if cleanup and not self.dry_run:
            logger.warning("\n警告: 即将删除旧目录！")
            logger.warning("请在确认备份后再执行此操作。")

            response = input("\n确认删除旧目录？(yes/no): ")
            if response.lower() == 'yes':
                self.cleanup_old_directories()
            else:
                logger.info("取消删除操作")

        logger.info("=" * 70)

        if self.dry_run:
            logger.info("\n这是干运行，没有实际修改文件。")
            logger.info("如果确认操作正确，请运行: python scripts/migrate_to_unified.py")


def main():
    """主函数"""
    import argparse

    parser = argparse.ArgumentParser(
        description='数据迁移工具 - 迁移到unified结构',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
示例:
  # 干运行（检查）
  python scripts/migrate_to_unified.py --dry-run

  # 执行迁移
  python scripts/migrate_to_unified.py

  # 执行迁移并删除旧文件
  python scripts/migrate_to_unified.py --cleanup

迁移映射:
  data/baostock/      -> data/unified/a_stock/daily/
  data/hk_stock/      -> data/unified/hk_stock/daily/
  data/us_stock/      -> data/unified/us_stock/daily/
        '''
    )

    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='干运行模式（不实际修改文件）'
    )

    parser.add_argument(
        '--cleanup',
        action='store_true',
        help='迁移后删除旧目录（需要确认）'
    )

    args = parser.parse_args()

    try:
        # 创建迁移器
        migrator = DataMigrator(
            project_root=project_root,
            dry_run=args.dry_run
        )

        # 执行迁移
        migrator.run(cleanup=args.cleanup)

    except KeyboardInterrupt:
        logger.info("\n用户中断迁移")
        sys.exit(130)
    except Exception as e:
        logger.error(f"迁移过程发生错误: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
