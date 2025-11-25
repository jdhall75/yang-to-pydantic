# YANG to Pydantic Converter

A pyang plugin that converts YANG data models to Python Pydantic classes, enabling type-safe data validation and serialization.

## Features

- Converts YANG modules to Pydantic v2 models
- Supports YANG built-in types, typedefs, enumerations, and unions
- Handles containers, lists, leaf, and leaf-list nodes
- Preserves YANG descriptions as Python docstrings and field descriptions
- Supports mandatory/optional fields and default values
- Generates clean, readable Python code

## Installation

```bash
# Install in development mode
pip install -e .

# Or install dependencies directly
pip install pyang pydantic
```

## Usage

### Basic Usage

Convert a YANG module to Pydantic models:

```bash
pyang -f pydantic -p pyang_plugins examples/simple-user.yang -o output.py
```

### Plugin Options

- `--pydantic-base-class`: Specify base class for generated models (default: BaseModel)
- `--pydantic-strict`: Enable strict mode for Pydantic models

Example with options:

```bash
pyang -f pydantic --pydantic-strict -p pyang_plugins examples/example-server.yang -o server_models.py
```

### Using the Generated Models

After generating the Pydantic models, you can use them in your Python code:

```python
from output import Users, User, UserRole

# Create a user instance
user = User(
    username="john_doe",
    email="john@example.com",
    role=UserRole.ADMIN,
    active=True,
    age=30
)

# Validate data
print(user.model_dump_json(indent=2))

# Type checking works
user.age = "invalid"  # Pydantic will raise a validation error
```

## Examples

Six example YANG modules are provided in the `examples/` directory:

1. **simple-user.yang** - Basic user management model
2. **example-server.yang** - More complex server configuration model with groupings, nested containers, and lists
3. **network-common.yang** - Common network definitions with reusable groupings
4. **network-interface.yang** - Network interface configuration using groupings (demonstrates `uses`)
5. **network-extensions.yang** - Extensions to network-interface using augments (demonstrates `augment`)
6. **protocol-choice.yang** - Protocol selection with choice/case statements (demonstrates `Literal` types)

### Generate Models from Examples

```bash
# Simple user model
pyang --plugindir pyang_plugins examples/simple-user.yang -o user_models.py

# Server configuration model
pyang --plugindir pyang_plugins examples/example-server.yang -o server_models.py

# Network interface with uses statement expansion
pyang --plugindir pyang_plugins -p examples \
    examples/network-common.yang \
    examples/network-interface.yang \
    -o network_models.py

# Network interface with augments
pyang --plugindir pyang_plugins -p examples \
    examples/network-common.yang \
    examples/network-interface.yang \
    examples/network-extensions.yang \
    -o network_models_full.py

# Protocol choice with Literal types
pyang --plugindir pyang_plugins \
    examples/protocol-choice.yang \
    -o protocol_models.py
```

### Advanced Features Demo

Run the comprehensive test to see `uses` and `augments` in action:

```bash
./test_advanced_features.sh
```

This will:
- Generate Pydantic models with expanded `uses` statements
- Apply `augments` from extension modules
- Validate the generated Python code
- Create and validate Pydantic instances at runtime

## YANG to Pydantic Mapping

| YANG Type | Python Type |
|-----------|-------------|
| int8, int16, int32, int64 | int |
| uint8, uint16, uint32, uint64 | int |
| decimal64 | float |
| string | str |
| boolean | bool |
| binary | bytes |
| enumeration | Enum (str) |
| union | Union[...] |
| container | Optional[Model] |
| list | List[Model] |
| leaf-list | List[type] |
| empty | bool |

## Project Structure

```
yang-to-pydantic/
├── pyang_plugins/
│   ├── __init__.py
│   └── pydantic.py              # Main plugin implementation
├── examples/
│   ├── simple-user.yang         # Basic example
│   ├── example-server.yang      # Server config with groupings
│   ├── network-common.yang      # Reusable groupings
│   ├── network-interface.yang   # Uses groupings
│   └── network-extensions.yang  # Augments network-interface
├── test_plugin.sh               # Basic test script
├── test_advanced_features.sh    # Advanced features test
├── pyproject.toml
└── README.md
```

## How It Works

The plugin works by:

1. Registering as a pyang output format plugin
2. Walking the YANG AST (Abstract Syntax Tree)
3. Converting YANG statements to Pydantic class definitions
4. Mapping YANG types to Python/Pydantic types
5. Generating Python code with proper imports and formatting

## Supported YANG Features

- ✅ Modules and submodules
- ✅ Typedefs (type aliases and enums)
- ✅ Groupings (emitted as Pydantic models)
- ✅ **Uses statements (fully expanded)**
- ✅ **Augments (fully supported, including cross-module)**
- ✅ Containers
- ✅ Lists with keys
- ✅ Leaf and leaf-list
- ✅ Enumerations
- ✅ Union types
- ✅ Default values
- ✅ Mandatory fields
- ✅ Descriptions
- ✅ **Choice/case statements with Literal types**
- ❌ Deviations (not yet supported)
- ❌ RPC/notifications (not yet supported)

### Uses Statement Support

The plugin fully expands `uses` statements by resolving and inlining grouping definitions:

```yang
grouping common-params {
  leaf name { type string; }
  leaf enabled { type boolean; }
}

container server {
  uses common-params;
  leaf port { type uint16; }
}
```

Generated Pydantic:
```python
class Server(BaseModel):
    # Expanded from uses: common-params
    name: Optional[str] = Field(default=None)
    enabled: Optional[bool] = Field(default=None)
    port: Optional[int] = Field(default=None)
```

### Augment Statement Support

The plugin applies augments from extension modules to target schemas:

```yang
// In base module
container interfaces {
  list interface {
    leaf name { type string; }
  }
}

// In extension module
augment "/interfaces/interface" {
  container statistics {
    leaf packets-sent { type uint64; }
  }
}
```

Generated Pydantic:
```python
class Interface(BaseModel):
    name: Optional[str] = Field(default=None)
    # Augmented fields from: /interfaces/interface
    statistics: Optional[Statistics] = Field(default=None)
```

### Choice/Case Statement Support

The plugin generates discriminated fields using Python's `Literal` type for YANG choice/case statements:

```yang
// In YANG
container connection {
  leaf name { type string; }

  choice protocol {
    case tcp {
      leaf tcp-port { type uint16; }
      leaf tcp-keepalive { type boolean; }
    }
    case udp {
      leaf udp-port { type uint16; }
    }
  }
}
```

Generated Pydantic:
```python
from typing import Literal

class Connection(BaseModel):
    name: Optional[str] = Field(default=None)
    # Choice: protocol (discriminator field)
    protocol_case: Optional[Literal["tcp", "udp"]] = Field(
        default=None,
        description="Active case for choice protocol"
    )
    # Case: tcp
    tcp_port: Optional[int] = Field(default=None)
    tcp_keepalive: Optional[bool] = Field(default=None)
    # Case: udp
    udp_port: Optional[int] = Field(default=None)
```

Benefits:
- **Type-safe discriminators**: IDE autocomplete for valid case names
- **Runtime validation**: Pydantic validates that only valid case names are used
- **Clear documentation**: Comments show which fields belong to which case
- **Proper optionality**: All choice fields are optional since only one case is active

## Requirements

- Python >= 3.8
- pyang >= 2.5.0
- pydantic >= 2.0.0

## Development

```bash
# Install in development mode with dev dependencies
pip install -e ".[dev]"

# Run tests (coming soon)
pytest

# Format code
black pyang_plugins/
```

## License

MIT

## Contributing

Contributions are welcome! Please feel free to submit issues or pull requests.

## TODO

- [ ] Add unit tests
- [ ] Support RPC and notification definitions
- [ ] Support deviation statements
- [ ] Add validation for YANG constraints (range, pattern, length, etc.)
- [ ] Generate Pydantic validators for complex constraints (when/must statements)
- [ ] Support for YANG 1.1 features (action, notification in containers)
- [ ] CLI tool wrapper for easier usage
- [ ] Support for identity and identityref with proper inheritance
- [ ] Improve choice statement handling (generate Union types)
- [ ] Support for leafref type resolution
- [ ] Add option to generate separate files per module
