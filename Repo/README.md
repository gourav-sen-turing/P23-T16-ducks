# HashBox

Container for finding Python objects by their attributes. Built on hash-based containers (`dict` and `set`), so it's 
very fast.

```
pip install hashbox
```

[![tests Actions Status](https://github.com/manimino/hashbox/workflows/tests/badge.svg)](https://github.com/manimino/hashbox/actions)
[![Coverage - 100%](https://img.shields.io/static/v1?label=Coverage&message=100%&color=2ea44f)](test/cov.txt)
[![license - MIT](https://img.shields.io/static/v1?label=license&message=MIT&color=2ea44f)](/LICENSE)
![python - 3.7+](https://img.shields.io/static/v1?label=python&message=3.7%2B&color=2ea44f)


### Usage:

```
from hashbox import HashBox

objects = [
    {'a': 1, 'b': 2}, 
    {'a': 1, 'b': 3}
]

hb = HashBox(
    objects,
    on=['a', 'b']
)

hb.find(
    match={'a': 1}, 
    exclude={'b': 3}
)  
# result: [{'a': 1, 'b': 2}]
```

The objects can be any type: class instances, namedtuples, dicts, strings, floats, ints, etc.

There are two classes available.
 - HashBox: can `add()` and `remove()` objects.
 - FrozenHashBox: much faster performance, memory-efficient, and immutable.

____

## Examples

### Match multiple values

Specify a list of values for an attribute to include / exclude values in the list.

```
from hashbox import HashBox

objects = [
    {'order': 1, 'size': 'regular', 'topping': 'smothered'}, 
    {'order': 2, 'size': 'regular', 'topping': 'diced'}, 
    {'order': 3, 'size': 'large', 'topping': 'covered'},
    {'order': 4, 'size': 'triple', 'topping': 'chunked'}
]

hb = HashBox(objects, on=['size', 'topping'])

hb.find(
    match={'size': ['regular', 'large']},  # match anything with size in ['regular', 'large'] 
    exclude={'topping': 'diced'}           # exclude where topping is 'diced'
)  # result: orders 1 and 3

hb.find(
    match={},                               # match all objects
    exclude={'size': ['regular', 'large']}  # where size is not in ['regular', 'large']
)  # result: order 4

```

### Nested attributes

Define a function to access nested attributes.

```
from hashbox import HashBox

class Order:
    def __init__(self, num, size, toppings):
        self.num = num
        self.size = size
        self.toppings = toppings
        
    def __repr__(self):
        return f"order: {self.num}, size: '{self.size}', toppings: {self.toppings}"
    
objects = [
    Order(1, 'regular', ['scattered', 'smothered', 'covered']),
    Order(2, 'large', ['scattered', 'covered', 'peppered']),
    Order(3, 'large', ['scattered', 'diced', 'chunked']),
    Order(4, 'triple', ['all the way']),
]

def has_cheese(obj):
    return 'covered' in obj.toppings or 'all the way' in obj.toppings

hb = HashBox(objects, ['size', has_cheese])

# returns orders 1, 2 and 4
hb.find({has_cheese: True})  
```

### Derived attributes

Find-by-function adds huge flexibility. Here we find string objects with certain characteristics.

```
from hashbox import FrozenHashBox

objects = ['mushrooms', 'peppers', 'onions']

def o_count(obj):
    return obj.count('o')

f = FrozenHashBox(objects, [o_count, len])
f.find({len: 6})       # returns ['onions']
f.find({o_count: 2})   # returns ['mushrooms', 'onions']
```

### Recipes
 
 - [Auto-updating](examples/update.py) - Keep HashBox updated when attribute values change
 - [Wordle solver](examples/wordle.ipynb) - Demonstrates using `functools.partials` to make many attribute functions
 - [Collision detection](examples/collision.py) - Find objects based on type and proximity (grid-based)
 - [Percentiles](examples/percentile.py) - Find by percentile (median, p99, etc.)

____

## Performance

Demo: [HashBox going 5x~10x faster than SQLite](examples/perf_demo.ipynb)

____

## How it works

Attribute values are stored by their hash, either in dicts (HashBox) or numpy 
arrays (FrozenHashBox). So values don't need to be comparable by greater than / less than, they only need to be 
hashable. This maximizes flexibility.

For each attribute value, a [unique ID](https://docs.python.org/3/library/functions.html#id) of each matching object is 
stored. During `find`, these IDs are retrieved as sets (HashBox) or
[sorted numpy arrays](https://pypi.org/project/sortednp/) (FrozenHashBox). Set operations 
such as intersection are then used to find the objects that fit all constraints.

____


# Turn 1: Model A response


Based on my analysis of the failing tests and the codebase, here's my understanding of the requirements and the issues that need to be addressed:

## **Current Problems and Requirements Analysis**

### **1. Missing Attribute Handling Issues**

**Current Behavior:**
- The `get_field()` function doesn't properly handle missing attributes - it tries to access dictionary keys or object attributes directly, causing KeyError or AttributeError exceptions
- Callable attribute functions that raise `MissingAttribute` are not handled at all
- Missing attributes are treated the same as `None` values

**Required Behavior (based on failing tests):**
- Objects with missing attributes should be excluded from `match` queries for that attribute
- Objects with missing attributes should be included in `exclude` queries for that attribute (since they don't have the excluded value)
- Callable attribute functions can raise `MissingAttribute` to indicate an attribute is missing
- The system should distinguish between "missing" and "None" values

### **2. Specific Test Failures Analysis**

**`test_missing_function`:**
- Tests a callable attribute function that raises `MissingAttribute` for odd numbers
- Expects even numbers to be found when matching `{even: True}`
- Expects odd numbers to be found when excluding `{even: True}`
- Currently fails because `MissingAttribute` exceptions are not caught and handled

**`test_missing_attributes`:**
- Tests dictionary objects with missing keys (e.g., `{'a': 1, 'b': 2}`, `{'a': 3}`, `{'b': 4}`, `{}`)
- Currently fails with `KeyError: 'a'` when trying to access missing dictionary keys
- Should handle missing dictionary keys gracefully

**`test_add_with_missing_attributes` / `test_remove_with_missing_attributes`:**
- Tests adding/removing objects with missing attributes
- Expects indices to only contain objects that actually have the attribute

**`test_add_none` / `test_empty_attribute` / `test_add_empty_attribute`:**
- Tests handling of `None` objects and `None` attribute values
- Should distinguish between missing attributes and attributes with `None` values

### **3. Index Length Issues**

Several tests expect `len(hb.indices[field])` to return the count of objects that have that field, not all objects. This suggests the indices should only track objects that actually have the attribute.

### **4. Areas Requiring Changes**

**1. `get_field()` function in `utils.py`:**
- Must handle `KeyError` for dictionaries
- Must handle `AttributeError` for objects
- Must catch and handle `MissingAttribute` exceptions from callable functions
- Should return a tuple `(value, has_attribute)` where `has_attribute` indicates if the attribute exists

**2. Index implementations:**
- `MutableFieldIndex` and `FrozenFieldIndex` need to only index objects that actually have the attribute
- `__len__` methods need to return count of indexed objects, not all objects
- Add/remove operations need to handle missing attributes gracefully

**3. Query logic:**
- `find()` with `match` should only return objects that have the matching attribute value
- `find()` with `exclude` should return objects that either don't have the attribute OR have a different value

**4. Both HashBox and FrozenHashBox implementations:**
- Need consistent handling of missing attributes across mutable and frozen versions
- `__contains__` improvements mentioned in the PR description for FrozenHashBox

## **Proposed Implementation Approach**

### **Phase 1: Fix `get_field()` function**
- Catch `KeyError`, `AttributeError`, and `MissingAttribute` exceptions
- Return appropriate success/failure indicators
- Handle the distinction between missing attributes and `None` values

### **Phase 2: Update Index Classes**
- Modify both `MutableFieldIndex` and `FrozenFieldIndex` to only track objects that have the attribute
- Implement proper `__len__` methods
- Update add/remove logic for mutable indices

### **Phase 3: Update Query Logic**
- Modify find operations in both HashBox and FrozenHashBox
- Ensure exclude queries properly handle missing attributes
- Test all edge cases with None vs missing attributes

### **Phase 4: Performance Optimizations**
- Implement `__contains__` improvements for FrozenHashBox
- Ensure the changes don't break existing functionality

**Key Insight:** The core requirement is to treat "missing attribute" as a distinct state from "attribute has None value", and the query semantics need to reflect this distinction properly.

# Turn 3: Model B response

## Summary

The comprehensive verification confirms that the missing attributes functionality is working correctly:

### ✅ **All 15 originally failing tests are passing**
- All tests in `test_missing_attribute.py` pass
- The `test_soak.py` test passes
- The complete test suite (132 tests) passes without any failures

### ✅ **Missing attributes functionality works correctly**
The demonstration shows:
- Dictionary objects with missing keys are handled properly
- Class objects with missing attributes work as expected
- Callable functions can raise `MissingAttribute` to indicate missing data
- Both HashBox and FrozenHashBox support missing attributes
- Index counts only reflect objects that actually have the attribute

### ✅ **Backward compatibility is maintained**
- Existing functionality continues to work exactly as before
- Performance is maintained for traditional use cases
- All existing query patterns work correctly
- Add/remove operations function normally

### ✅ **Edge cases are handled robustly**
- Empty objects work correctly
- Mix of None, empty values, and missing attributes are distinguished
- Nested attributes with missing data are handled
- Various exception types in callables are treated appropriately
- FrozenHashBox handles cases where no objects have an attribute

### ✅ **None vs Missing distinction is clear**
The implementation correctly distinguishes between:
- **Missing attribute**: Object doesn't have the attribute at all
- Not included in match queries for that attribute
- Included in exclude queries (since they don't have the excluded value)
- **None value**: Object has the attribute but its value is None
- Can be matched with `match={'attr': None}`
- Can be excluded with `exclude={'attr': None}`

The implementation successfully adds missing attribute support while maintaining full backward compatibility and robust handling of edge cases.
