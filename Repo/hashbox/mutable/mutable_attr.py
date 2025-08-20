from typing import Callable, Union, Dict, Any, Iterable, Optional

from cykhash import Int64Set

from hashbox.constants import TUPLE_SIZE_MAX, SET_SIZE_MIN
from hashbox.init_helpers import compute_mutable_dict
from hashbox.utils import get_field


class MutableFieldIndex:
    """
    Stores the possible values of this field in a collection of buckets.
    Several values may be allocated to the same bucket for space efficiency reasons.
    """

    def __init__(
        self,
        field: Union[Callable, str],
        obj_map: Dict[int, Any],
        objs: Optional[Iterable[Any]] = None
    ):
        self.field = field
        self.obj_map = obj_map
        if objs:
            self.d = compute_mutable_dict(objs, field)
        else:
            self.d = dict()

    def get_obj_ids(self, val: Any) -> Int64Set:
        ids = self.d.get(val, Int64Set())
        if isinstance(ids, tuple):
            return Int64Set(ids)
        elif isinstance(ids, Int64Set):
            return ids
        else:
            return Int64Set([ids])

    def add(self, ptr: int, obj: Any):
        val, has_attr = get_field(obj, self.field)
        if not has_attr:
            # Don't index objects that are missing this attribute
            return

        if val in self.d:
            if isinstance(self.d[val], tuple):
                if len(self.d[val]) == TUPLE_SIZE_MAX:
                    self.d[val] = Int64Set(self.d[val])
                    self.d[val].add(ptr)
                else:
                    self.d[val] = tuple(list(self.d[val]) + [ptr])
            elif isinstance(self.d[val], Int64Set):
                self.d[val].add(ptr)
            else:
                self.d[val] = (self.d[val], ptr)
        else:
            self.d[val] = ptr

    def remove(self, ptr: int, obj: Any):
        val, has_attr = get_field(obj, self.field)
        if not has_attr:
            # Object doesn't have this attribute, so it wasn't indexed
            return

        if val not in self.d:
            # Value not in index, object might have been modified
            raise KeyError(f"Object with value {val} for field {self.field} not found in index")

        obj_ids = self.d[val]
        if isinstance(obj_ids, tuple) or isinstance(obj_ids, Int64Set):
            if isinstance(obj_ids, tuple):
                if ptr not in obj_ids:
                    raise KeyError(f"Object not found in index for field {self.field}")
                self.d[val] = tuple(obj_id for obj_id in obj_ids if obj_id != ptr)
                if len(self.d[val]) == 1:
                    self.d[val] = self.d[val][0]
                elif len(self.d[val]) == 0:
                    del self.d[val]
            else:
                if ptr not in self.d[val]:
                    raise KeyError(f"Object not found in index for field {self.field}")
                self.d[val].remove(ptr)
                if len(self.d[val]) < SET_SIZE_MIN and len(self.d[val]) > 0:
                    self.d[val] = tuple(self.d[val])
                elif len(self.d[val]) == 0:
                    del self.d[val]
        else:
            if self.d[val] != ptr:
                raise KeyError(f"Object not found in index for field {self.field}")
            del self.d[val]

    def __len__(self):
        tot = 0
        for key, val in self.d.items():
            if isinstance(val, tuple) or isinstance(val, Int64Set):
                tot += len(val)
            else:
                tot += 1
        return tot
