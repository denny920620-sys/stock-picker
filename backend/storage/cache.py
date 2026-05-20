"""数据缓存模块 - LRU缓存、增量更新"""
import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
from collections import OrderedDict
from pathlib import Path
import json
import hashlib

import sys
sys.path.insert(0, str(Path(__file__).parent.parent.parent))


@dataclass
class CacheEntry:
    """缓存条目"""
    key: str
    value: Any
    timestamp: datetime
    ttl: Optional[timedelta] = None  # 过期时间
    access_count: int = 0
    last_access: Optional[datetime] = None


class LRUCache:
    """
    LRU (Least Recently Used) 缓存

    特点:
    - 固定容量限制
    - 支持过期时间
    - 自动淘汰最久未使用的数据
    """

    def __init__(self, capacity: int = 100, default_ttl: Optional[timedelta] = None):
        """
        初始化LRU缓存

        Args:
            capacity: 最大缓存条目数
            default_ttl: 默认过期时间
        """
        self.capacity = capacity
        self.default_ttl = default_ttl
        self._cache: OrderedDict[str, CacheEntry] = OrderedDict()

    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存值

        Args:
            key: 缓存键

        Returns:
            缓存值或None
        """
        if key not in self._cache:
            return None

        entry = self._cache[key]

        # 检查是否过期
        if entry.ttl and (datetime.now() - entry.timestamp) > entry.ttl:
            del self._cache[key]
            return None

        # 更新访问信息
        entry.access_count += 1
        entry.last_access = datetime.now()
        self._cache.move_to_end(key)

        return entry.value

    def set(self, key: str, value: Any, ttl: Optional[timedelta] = None) -> None:
        """
        设置缓存值

        Args:
            key: 缓存键
            value: 缓存值
            ttl: 过期时间
        """
        # 如果已存在，移除
        if key in self._cache:
            del self._cache[key]

        # 如果满了，移除最久未使用的
        if len(self._cache) >= self.capacity:
            self._cache.popitem(last=False)

        # 添加新条目
        ttl = ttl or self.default_ttl
        self._cache[key] = CacheEntry(
            key=key,
            value=value,
            timestamp=datetime.now(),
            ttl=ttl,
            access_count=0,
            last_access=None
        )

    def delete(self, key: str) -> None:
        """删除缓存条目"""
        if key in self._cache:
            del self._cache[key]

    def clear(self) -> None:
        """清空缓存"""
        self._cache.clear()

    def contains(self, key: str) -> bool:
        """检查键是否存在且未过期"""
        if key not in self._cache:
            return False

        entry = self._cache[key]
        if entry.ttl and (datetime.now() - entry.timestamp) > entry.ttl:
            del self._cache[key]
            return False

        return True

    def size(self) -> int:
        """当前缓存条目数"""
        return len(self._cache)

    def cleanup_expired(self) -> int:
        """清理过期条目，返回清理数量"""
        expired_keys = []
        now = datetime.now()

        for key, entry in self._cache.items():
            if entry.ttl and (now - entry.timestamp) > entry.ttl:
                expired_keys.append(key)

        for key in expired_keys:
            del self._cache[key]

        return len(expired_keys)

    def get_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        total_access = sum(e.access_count for e in self._cache.values())
        return {
            'size': len(self._cache),
            'capacity': self.capacity,
            'total_access': total_access,
            'hit_rate': total_access / max(1, len(self._cache)),
            'oldest_entry': min(e.timestamp for e in self._cache.values()) if self._cache else None
        }


class DataCacheManager:
    """
    数据缓存管理器

    功能:
    - LRU内存缓存
    - 文件持久化缓存
    - 增量数据更新
    """

    def __init__(self, cache_dir: str = './data_cache',
                 memory_capacity: int = 100,
                 default_ttl_hours: int = 24):
        """
        初始化缓存管理器

        Args:
            cache_dir: 缓存文件目录
            memory_capacity: 内存缓存容量
            default_ttl_hours: 默认过期时间（小时）
        """
        self.cache_dir = Path(cache_dir)
        self.cache_dir.mkdir(parents=True, exist_ok=True)

        default_ttl = timedelta(hours=default_ttl_hours)
        self.memory_cache = LRUCache(capacity=memory_capacity, default_ttl=default_ttl)

        # 股票数据最后更新时间
        self._stock_last_update: Dict[str, datetime] = {}
        self._load_last_updates()

    def _get_cache_key(self, stock_code: str, days: int, data_type: str = 'kline') -> str:
        """生成缓存键"""
        key_str = f"{data_type}_{stock_code}_{days}"
        return hashlib.md5(key_str.encode()).hexdigest()

    def _get_cache_file_path(self, cache_key: str) -> Path:
        """获取缓存文件路径"""
        return self.cache_dir / f"{cache_key}.json"

    def _load_last_updates(self):
        """加载最后更新时间记录"""
        file_path = self.cache_dir / 'last_updates.json'
        if file_path.exists():
            try:
                with open(file_path, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    for code, ts_str in data.items():
                        self._stock_last_update[code] = datetime.fromisoformat(ts_str)
            except Exception:
                pass

    def _save_last_updates(self):
        """保存最后更新时间记录"""
        file_path = self.cache_dir / 'last_updates.json'
        try:
            data = {
                code: ts.isoformat()
                for code, ts in self._stock_last_update.items()
            }
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f)
        except Exception:
            pass

    def get_kline_data(self, stock_code: str, days: int,
                      fetch_func: Any = None) -> Optional[pd.DataFrame]:
        """
        获取K线数据（支持增量更新）

        Args:
            stock_code: 股票代码
            days: 需要的天数
            fetch_func: 获取新数据的函数，签名: (code, days) -> DataFrame

        Returns:
            K线数据DataFrame
        """
        cache_key = self._get_cache_key(stock_code, days)

        # 首先尝试内存缓存
        cached_data = self.memory_cache.get(cache_key)
        if cached_data is not None:
            return cached_data

        # 尝试文件缓存
        cache_file = self._get_cache_file_path(cache_key)
        if cache_file.exists():
            try:
                cached_df = pd.read_json(cache_file, orient='split')

                # 检查是否需要增量更新
                last_update = self._stock_last_update.get(stock_code)
                needs_update = self._needs_update(last_update, stock_code)

                if needs_update and fetch_func:
                    # 增量更新
                    new_data = self._incremental_update(
                        stock_code, cached_df, fetch_func
                    )
                    if new_data is not None:
                        # 保存到缓存
                        self._save_to_cache(cache_key, new_data, cache_file)
                        self._stock_last_update[stock_code] = datetime.now()
                        self._save_last_updates()
                        return new_data

                return cached_df
            except Exception:
                pass

        # 缓存未命中，获取新数据
        if fetch_func:
            try:
                new_data = fetch_func(stock_code, days)
                if new_data is not None and len(new_data) > 0:
                    self._save_to_cache(cache_key, new_data, cache_file)
                    self._stock_last_update[stock_code] = datetime.now()
                    self._save_last_updates()
                return new_data
            except Exception:
                pass

        return None

    def _needs_update(self, last_update: Optional[datetime], stock_code: str) -> bool:
        """判断是否需要更新"""
        if not last_update:
            return True

        # 交易日判断（简化版：工作日且不在假期）
        now = datetime.now()
        if now.date() <= last_update.date():
            return False

        # 如果是周一，检查周末是否有数据
        if now.weekday() == 0:  # 周一
            if last_update.date() >= now.date() - timedelta(days=3):
                return False
        else:
            if last_update.date() >= now.date() - timedelta(days=1):
                return False

        return True

    def _incremental_update(self, stock_code: str, existing_df: pd.DataFrame,
                           fetch_func: Any) -> Optional[pd.DataFrame]:
        """
        增量更新数据

        Args:
            stock_code: 股票代码
            existing_df: 已有数据
            fetch_func: 获取数据函数

        Returns:
            更新后的数据
        """
        try:
            # 计算需要获取的天数
            last_date = existing_df.index[-1] if len(existing_df) > 0 else None
            if last_date is None:
                return None

            days_since = (datetime.now() - last_date).days
            days_to_fetch = max(10, days_since + 5)  # 多取几天确保覆盖

            # 获取新数据
            new_data = fetch_func(stock_code, days_to_fetch)
            if new_data is None or len(new_data) == 0:
                return None

            # 合并数据（去重）
            combined_df = pd.concat([existing_df, new_data])
            combined_df = combined_df[~combined_df.index.duplicated(keep='last')]
            combined_df = combined_df.sort_index()

            return combined_df

        except Exception:
            return None

    def _save_to_cache(self, cache_key: str, data: pd.DataFrame, cache_file: Path):
        """保存数据到缓存"""
        try:
            # 保存到文件
            data.to_json(cache_file, orient='split', date_format='iso')

            # 保存到内存
            self.memory_cache.set(cache_key, data.copy())

        except Exception:
            pass

    def save_data(self, stock_code: str, days: int, data: pd.DataFrame,
                  data_type: str = 'kline'):
        """主动保存数据到缓存"""
        cache_key = self._get_cache_key(stock_code, days, data_type)
        cache_file = self._get_cache_file_path(cache_key)
        self._save_to_cache(cache_key, data, cache_file)
        self._stock_last_update[stock_code] = datetime.now()
        self._save_last_updates()

    def clear_stock_cache(self, stock_code: str):
        """清除指定股票的缓存"""
        # 清除内存缓存
        keys_to_remove = [k for k in self.memory_cache._cache.keys() if stock_code in k]
        for key in keys_to_remove:
            self.memory_cache.delete(key)

        # 清除文件缓存
        for cache_file in self.cache_dir.glob("*.json"):
            if stock_code in cache_file.name:
                try:
                    cache_file.unlink()
                except Exception:
                    pass

        # 更新最后更新时间
        if stock_code in self._stock_last_update:
            del self._stock_last_update[stock_code]
            self._save_last_updates()

    def clear_all_cache(self):
        """清除所有缓存"""
        self.memory_cache.clear()

        for cache_file in self.cache_dir.glob("*.json"):
            try:
                cache_file.unlink()
            except Exception:
                pass

        self._stock_last_update.clear()
        self._save_last_updates()

    def cleanup_expired_files(self, max_age_days: int = 30):
        """清理过期的缓存文件"""
        cutoff = datetime.now() - timedelta(days=max_age_days)
        cleaned = 0

        for cache_file in self.cache_dir.glob("*.json"):
            try:
                mtime = datetime.fromtimestamp(cache_file.stat().st_mtime)
                if mtime < cutoff:
                    cache_file.unlink()
                    cleaned += 1
            except Exception:
                pass

        return cleaned

    def get_cache_stats(self) -> Dict[str, Any]:
        """获取缓存统计"""
        memory_stats = self.memory_cache.get_stats()

        file_count = len(list(self.cache_dir.glob("*.json")))
        total_size = sum(f.stat().st_size for f in self.cache_dir.glob("*.json"))

        return {
            'memory': memory_stats,
            'files': {
                'count': file_count,
                'total_size_bytes': total_size,
                'total_size_mb': total_size / (1024 * 1024)
            },
            'tracked_stocks': len(self._stock_last_update)
        }


# 便捷函数
def create_cache_manager(cache_dir: str = './data_cache',
                        memory_capacity: int = 100) -> DataCacheManager:
    """创建数据缓存管理器"""
    return DataCacheManager(cache_dir=cache_dir, memory_capacity=memory_capacity)


# 全局缓存实例（可选）
_global_cache_manager: Optional[DataCacheManager] = None


def get_global_cache_manager() -> DataCacheManager:
    """获取全局缓存管理器"""
    global _global_cache_manager
    if _global_cache_manager is None:
        _global_cache_manager = create_cache_manager()
    return _global_cache_manager


def set_global_cache_manager(manager: DataCacheManager):
    """设置全局缓存管理器"""
    global _global_cache_manager
    _global_cache_manager = manager
