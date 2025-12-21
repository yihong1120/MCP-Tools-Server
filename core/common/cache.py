from __future__ import annotations

from collections import OrderedDict
from collections.abc import Hashable
from collections.abc import Iterable
from collections.abc import Iterator


class LRU:
    """
    A simple LRU (Least Recently Used) cache.

    Attributes:
        capacity: Maximum number of items the cache will hold.
        _store: Internal OrderedDict storing key → value mapping, ordered
                from oldest (left) to newest (right).
    """

    def __init__(self, capacity: int = 256) -> None:
        """Initialise an LRU cache.

        Args:
            capacity: Positive integer specifying how many entries the cache
                may hold. Values < 1 raise ValueError.

        Raises:
            ValueError: If ``capacity`` is less than 1.
        """
        if capacity < 1:
            raise ValueError('capacity must be >= 1')
        # store capacity as int (defensive) and use OrderedDict for ordering
        self.capacity: int = int(capacity)
        # _store maps Hashable keys to arbitrary Python objects.
        self._store: OrderedDict[Hashable, object] = OrderedDict()

    def get(
        self,
        key: Hashable,
        default: object | None = None,
    ) -> object | None:
        """Retrieve an item and mark it as recently used.

        If ``key`` is present the item is moved to the newest position
        (most recently used) and its value is returned. If the key is not
        present, ``default`` is returned.

        Args:
            key: Hashable key to fetch.
            default: Value to return if ``key`` is absent (defaults to None).

        Returns:
            The value associated with ``key`` if present, otherwise
            ``default``.
        """
        if key in self._store:
            # Move this key to the end to indicate recent use.
            self._store.move_to_end(key, last=True)
            return self._store[key]
        return default

    def set(self, key: Hashable, value: object) -> None:
        """Set or update a cache entry and mark it as recently used.

        If ``key`` already exists its value is updated and the entry is
        moved to the end (most recently used). If adding the new entry
        causes the cache to exceed ``capacity``, the oldest entry is evicted.

        Args:
            key: Hashable key to set.
            value: Value to associate with ``key``.
        """
        # Assigning will overwrite an existing key if present.
        self._store[key] = value
        # Ensure this key is the most recent.
        self._store.move_to_end(key, last=True)
        # Evict the oldest item if we exceed capacity.
        if len(self._store) > self.capacity:
            # popitem(last=False) removes the oldest entry.
            self._store.popitem(last=False)

    def delete(self, key: Hashable) -> bool:
        """Delete a key from the cache.

        Args:
            key: Hashable key to remove.

        Returns:
            True if the key was present and removed, False otherwise.
        """
        # pop returns None if key not present (second arg), so compare.
        return self._store.pop(key, None) is not None

    def clear(self) -> None:
        """Remove all entries from the cache."""
        self._store.clear()

    def __contains__(self, key: Hashable) -> bool:
        """Support membership test ``key in cache``."""
        return key in self._store

    def __len__(self) -> int:
        """Return the number of items currently in the cache."""
        return len(self._store)

    def keys(self) -> Iterable[Hashable]:
        """Return an iterable view of keys in order from oldest to newest.

        Returns:
            An iterable of keys ordered from least recently used to most
            recently used.
        """
        return self._store.keys()

    def values(self) -> Iterable[object]:
        """Return an iterable view of values in order from oldest to newest.

        Returns:
            An iterable of values ordered from least recently used to most
            recently used.
        """
        return self._store.values()

    def items(self) -> Iterable[tuple[Hashable, object]]:
        """Return an iterable view of (key, value) pairs in order.

        Returns:
            An iterable of (key, value) tuples ordered from least to most
            recently used.
        """
        return self._store.items()

    def __iter__(self) -> Iterator[Hashable]:
        """Iterate over keys from oldest to newest.

        Yields:
            Keys in ascending recency (oldest first).
        """
        return iter(self._store)
