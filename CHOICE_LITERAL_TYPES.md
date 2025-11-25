# Choice/Case Statements with Literal Types

## Overview

The YANG to Pydantic plugin now supports YANG `choice` and `case` statements using Python's `Literal` type for type-safe discriminators.

## What's New

### Before (Basic Support)
Previously, choice statements were handled with simple comments:

```python
class Connection(BaseModel):
    # choice: protocol
    tcp_port: Optional[int] = Field(default=None)
    udp_port: Optional[int] = Field(default=None)
```

Problems:
- No way to know which case is active
- No type validation
- All fields always optional without context

### After (Literal Type Support)
Now generates discriminator fields with Literal types:

```python
class Connection(BaseModel):
    # Choice: protocol (discriminator field)
    protocol_case: Optional[Literal["tcp", "udp"]] = Field(
        default=None,
        description="Active case for choice protocol"
    )
    # Case: tcp
    tcp_port: Optional[int] = Field(default=None)
    # Case: udp
    udp_port: Optional[int] = Field(default=None)
```

Benefits:
- ✅ **Type-safe**: Literal types provide IDE autocomplete
- ✅ **Validated**: Pydantic rejects invalid case names at runtime
- ✅ **Self-documenting**: Clear which fields belong to which case
- ✅ **YANG-compliant**: All choice fields are properly optional

## Features

### 1. Discriminator Fields
- Automatically generated `<choice_name>_case` field
- Uses `Literal` type with all valid case names
- Optional by default (can be None if no case is selected)
- Includes description explaining it's a discriminator

### 2. Case Comments
- Each case is clearly marked with a comment
- Includes case description if provided in YANG
- Fields are grouped under their respective cases

### 3. Nested Choices
- Supports choices within choices
- Each nested choice gets its own discriminator field
- Example: HTTP protocol with nested security choice

### 4. Proper Field Optionality
- All fields inside choice cases are made optional
- Even mandatory YANG fields become optional in Pydantic
- This reflects YANG semantics: only one case is active

## Example

### YANG Input
```yang
container connection {
  choice protocol {
    description "Transport protocol selection";
    
    case tcp {
      description "TCP protocol configuration";
      leaf tcp-port { 
        type uint16; 
        mandatory true;  // Note: mandatory!
      }
      leaf tcp-keepalive { type boolean; }
    }
    
    case udp {
      description "UDP protocol configuration";
      leaf udp-port { type uint16; }
    }
    
    case http {
      leaf http-url { type string; }
      
      choice security {
        case basic-auth {
          leaf username { type string; }
          leaf password { type string; }
        }
        case token-auth {
          leaf token { type string; }
        }
      }
    }
  }
}
```

### Generated Pydantic
```python
from typing import Optional, Literal
from pydantic import BaseModel, Field

class Connection(BaseModel):
    """Connection configuration"""
    
    # Choice: protocol (discriminator field)
    protocol_case: Optional[Literal["tcp", "udp", "http"]] = Field(
        default=None,
        description="Active case for choice protocol"
    )
    
    # Case: tcp - TCP protocol configuration
    tcp_port: Optional[int] = Field(default=None)  # Made optional!
    tcp_keepalive: Optional[bool] = Field(default=None)
    
    # Case: udp - UDP protocol configuration
    udp_port: Optional[int] = Field(default=None)
    
    # Case: http
    http_url: Optional[str] = Field(default=None)
    
    # Choice: security (discriminator field)
    security_case: Optional[Literal["basic-auth", "token-auth"]] = Field(
        default=None,
        description="Active case for choice security"
    )
    
    # Case: basic-auth
    username: Optional[str] = Field(default=None)
    password: Optional[str] = Field(default=None)
    
    # Case: token-auth
    token: Optional[str] = Field(default=None)
```

### Usage
```python
# Create a TCP connection
tcp_conn = Connection(
    protocol_case="tcp",  # Literal validates this!
    tcp_port=9000,
    tcp_keepalive=True
)

# Create HTTP with token auth
http_conn = Connection(
    protocol_case="http",
    http_url="https://api.example.com",
    security_case="token-auth",  # Nested choice
    token="abc123"
)

# Invalid case name - raises ValidationError!
bad_conn = Connection(
    protocol_case="invalid"  # ❌ Not in Literal["tcp", "udp", "http"]
)
```

## Implementation Details

### Code Changes
1. **Import Literal**: Added to generated imports
2. **Discriminator field**: Created for each choice with all case names
3. **Case filtering**: Only data definition statements emitted, metadata skipped
4. **Optionality**: New `in_choice` parameter tracks when inside choice/case
5. **Recursive handling**: Nested choices properly supported

### Files Modified
- `pyang_plugins/pydantic.py`:
  - Added `Literal` to generated imports
  - Updated `emit_field()` with `in_choice` parameter
  - Rewrote choice/case handler to generate discriminator
  - Made all choice fields optional regardless of YANG mandatory status

### New Example
- `examples/protocol-choice.yang`: Comprehensive choice/case demo
  - Multiple top-level choices
  - Nested choices (HTTP security)
  - Various data types
  - Mandatory fields in cases

## Testing

All existing tests pass, plus new comprehensive tests:

```bash
# Test choice/case generation
pyang --plugindir pyang_plugins -f pydantic \
    examples/protocol-choice.yang -o protocol_models.py

# Verify Python syntax
python3 -m py_compile protocol_models.py

# Test runtime validation
python3 test_choice_literals.py
```

Test coverage:
- ✅ Discriminator field generation
- ✅ Literal type validation
- ✅ Case field optionality
- ✅ Nested choices
- ✅ Invalid case rejection
- ✅ JSON serialization

## Future Enhancements

Potential improvements:
1. **Discriminated Unions**: Use Pydantic's discriminated union feature
2. **Separate Case Models**: Generate individual models for each case
3. **Mutual Exclusion**: Add validators to enforce only one case active
4. **Case Validation**: Validate that fields match the active case

## Migration Guide

No breaking changes - all existing code continues to work.

If you have YANG files with choice statements:
- Regenerate models to get Literal types
- Update code to set `<choice>_case` field
- Enjoy type-safe discriminators!

## Summary

This enhancement brings YANG choice/case statements into the modern Python type system:
- **Type safety** via Literal types
- **Runtime validation** via Pydantic
- **Better IDE support** with autocomplete
- **Self-documenting** code with clear case markers
- **YANG-compliant** optionality semantics

Choice/case statements are now first-class citizens in the generated Pydantic models! 🎉
