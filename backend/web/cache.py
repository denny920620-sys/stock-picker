
"""
内存缓存管理模块
用于缓存热点数据，提升性能
"""
import time
from dataclasses import dataclass
from typing import Any, Optional
from collections import OrderedDict


@dataclass
class CacheItem:
    data: Any
    expiry: float


class MemoryCache:
    """简单的内存缓存实现，支持过期和 LRU"""

    def __init__(self, max_size: int = 100, default_ttl: int = 300):
        """
        初始化缓存

        Args:
            max_size: 最大缓存数量，超过后 LRU 淘汰
            default_ttl: 默认过期时间（秒）
        """
        self._cache: OrderedDict[str, CacheItem] = OrderedDict()
        self._max_size = max_size
        self._default_ttl = default_ttl

    def set(self, key: str, data: Any, ttl: Optional[int] = None) -> None:
        """
        设置缓存

        Args:
            key: 缓存键
            data: 缓存数据
            ttl: 过期时间（秒），None 则使用默认值
        """
        # 检查是否已存在，存在则先删除
        if key in self._cache:
            del self._cache[key]

        # 检查是否超过最大大小，删除最旧的
        if len(self._cache) >= self._max_size:
            self._cache.popitem(last=False)

        # 计算过期时间
        ttl = ttl if ttl is not None else self._default_ttl
        expiry = time.time() + ttl

        self._cache[key] = CacheItem(data=data, expiry=expiry)

    def get(self, key: str) -> Optional[Any]:
        """
        获取缓存

        Args:
            key: 缓存键

        Returns:
            缓存数据，不存在或过期则返回 None
        """
        if key not in self._cache:
            return None

        item = self._cache[key]

        # 检查是否过期
        if time.time() > item.expiry:
            del self._cache[key]
            return None

        # LRU: 移到最后（最新）
        self._cache.move_to_end(key)
        return item.data

    def delete(self, key: str) -> bool:
        """
        删除缓存

        Args:
            key: 缓存键

        Returns:
            是否成功删除
        """
        if key in self._cache:
            del self._cache[key]
            return True
        return False

    def clear(self) -> None:
        """清空所有缓存"""
        self._cache.clear()

    def exists(self, key: str) -> bool:
        """检查键是否存在且未过期"""
        if key not in self._cache:
            return False
        if time.time() > self._cache[key].expiry:
            del self._cache[key]
            return False
        return True


# 全局缓存实例
_cache: Optional[MemoryCache] = None


def get_cache() -> MemoryCache:
    """获取全局缓存实例"""
    global _cache
    if _cache is None:
        _cache = MemoryCache()
    return _cache
