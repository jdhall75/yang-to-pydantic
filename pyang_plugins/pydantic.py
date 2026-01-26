"""
Pyang plugin to emit Pydantic models from YANG modules.

This plugin converts YANG data models to Python Pydantic classes,
enabling type-safe data validation and serialization.
"""

import optparse
from typing import Any
from pyang import plugin


def pyang_plugin_init():
    """Initialize the pydantic plugin."""
    plugin.register_plugin(PydanticPlugin())


class PydanticPlugin(plugin.PyangPlugin):
    """Pyang plugin for Pydantic output format."""

    def add_output_format(self, fmts):
        """Add 'pydantic' as an output format."""
        self.multiple_modules = True
        fmts['pydantic'] = self

    def add_opts(self, optparser):
        """Add plugin-specific command line options."""
        optlist = [
            optparse.make_option(
                '--pydantic-base-class',
                dest='pydantic_base_class',
                default='BaseModel',
                help='Base class for generated models (default: BaseModel)'
            ),
            optparse.make_option(
                '--pydantic-strict',
                dest='pydantic_strict',
                action='store_true',
                default=False,
                help='Enable strict mode for Pydantic models'
            ),
        ]
        g = optparser.add_option_group('Pydantic output specific options')
        g.add_options(optlist)

    def setup_ctx(self, ctx):
        """Setup the context."""
        if ctx.opts.format == 'pydantic':
            ctx.implicit_errors = False

    def setup_fmt(self, ctx):
        """Setup the formatter."""
        ctx.implicit_errors = False

    def emit(self, ctx, modules, fd):
        """Emit Pydantic models from YANG modules."""
        emit_pydantic(ctx, modules, fd)


def emit_pydantic(ctx, modules, fd):
    """Generate Pydantic models from YANG modules."""
    emitter = PydanticEmitter(ctx, modules)

    # Emit imports
    fd.write('"""Auto-generated Pydantic models from YANG modules."""\n\n')
    fd.write('from typing import Optional, List, Union, Any, Literal\n')
    fd.write('from pydantic import BaseModel, Field, ConfigDict, model_validator\n')
    fd.write('from enum import Enum\n\n\n')

    # Process each module
    for module in modules:
        emitter.emit_module(module, fd)


class PydanticEmitter:
    """Emitter for converting YANG to Pydantic."""

    def __init__(self, ctx, modules):
        self.ctx = ctx
        self.modules = modules
        self.processed_typedefs = {}
        self.generated_classes = set()
        self.groupings = {}  # Map of grouping name -> (module, grouping statement)
        self.augments = {}  # Map of target path -> list of augment statements
        self.current_module = None

        # Build grouping and augment registries
        self._build_registries()

    def _build_registries(self):
        """Build registries of groupings and augments from all modules."""
        for module in self.modules:
            # Collect groupings
            for stmt in module.substmts:
                if stmt.keyword == 'grouping':
                    # Store with module prefix for namespacing
                    grouping_name = stmt.arg
                    if hasattr(module, 'i_prefix'):
                        qualified_name = f"{module.i_prefix}:{grouping_name}"
                        self.groupings[qualified_name] = (module, stmt)
                    # Also store without prefix for local references
                    self.groupings[grouping_name] = (module, stmt)

            # Collect augments
            self._collect_augments(module, module.substmts)

    def _collect_augments(self, module, stmts):
        """Recursively collect augment statements."""
        for stmt in stmts:
            if stmt.keyword == 'augment':
                target_path = stmt.arg
                if target_path not in self.augments:
                    self.augments[target_path] = []
                self.augments[target_path].append((module, stmt))

            # Recursively check nested statements
            if hasattr(stmt, 'substmts'):
                self._collect_augments(module, stmt.substmts)

    def _resolve_grouping(self, grouping_name):
        """Resolve a grouping by name, checking current module and imports."""
        # Check if it has a prefix (e.g., "net-common:ipv4-address-config")
        if ':' in grouping_name:
            prefix, local_name = grouping_name.split(':', 1)

            # Resolve the prefix to the actual module
            if self.current_module and hasattr(self.current_module, 'i_prefixes'):
                # i_prefixes maps prefix -> (module_name, module_object)
                if prefix in self.current_module.i_prefixes:
                    target_module_name, target_module = self.current_module.i_prefixes[prefix]

                    # Look for the grouping in the target module
                    if target_module and hasattr(target_module, 'substmts'):
                        for stmt in target_module.substmts:
                            if stmt.keyword == 'grouping' and stmt.arg == local_name:
                                return stmt

            # Also try the qualified name in our registry
            if grouping_name in self.groupings:
                module, stmt = self.groupings[grouping_name]
                return stmt
        else:
            # No prefix - look in current module first
            if grouping_name in self.groupings:
                module, stmt = self.groupings[grouping_name]
                # Check if it's from the current module
                if module == self.current_module:
                    return stmt
                # If not, it might be a global lookup
                return stmt

            # Try with current module prefix
            if self.current_module and hasattr(self.current_module, 'i_prefix'):
                qualified_name = f"{self.current_module.i_prefix}:{grouping_name}"
                if qualified_name in self.groupings:
                    module, stmt = self.groupings[qualified_name]
                    return stmt

        return None

    def emit_module(self, module, fd):
        """Emit a YANG module as Pydantic models."""
        self.current_module = module

        fd.write(f'# Module: {module.arg}\n')
        if hasattr(module, 'i_prefix'):
            fd.write(f'# Prefix: {module.i_prefix}\n')

        # Get description if available
        desc = get_description(module)
        if desc:
            fd.write(f'# {desc}\n')
        fd.write('\n')

        # Process typedefs first
        for stmt in module.substmts:
            if stmt.keyword == 'typedef':
                self.emit_typedef(stmt, fd)

        # Process groupings
        for stmt in module.substmts:
            if stmt.keyword == 'grouping':
                self.emit_grouping(stmt, fd)

        # Process containers and lists
        for stmt in module.substmts:
            if stmt.keyword in ('container', 'list'):
                self.emit_class(stmt, fd)

    def emit_typedef(self, stmt, fd):
        """Emit a typedef as a type alias or Enum."""
        type_stmt = stmt.search_one('type')
        if not type_stmt:
            return

        name = to_class_name(stmt.arg)

        # Handle enumerations
        if type_stmt.arg == 'enumeration':
            fd.write(f'class {name}(str, Enum):')
            desc = get_description(stmt)
            if desc:
                fd.write(f'\n    """{desc}"""\n')
            else:
                fd.write('\n')

            for enum_stmt in type_stmt.substmts:
                if enum_stmt.keyword == 'enum':
                    enum_name = to_enum_name(enum_stmt.arg)
                    enum_value = enum_stmt.arg
                    enum_desc = get_description(enum_stmt)
                    if enum_desc:
                        fd.write(f'    # {enum_desc}\n')
                    fd.write(f'    {enum_name} = "{enum_value}"\n')
            fd.write('\n\n')
            self.processed_typedefs[stmt.arg] = name

        # Handle unions and other types
        elif type_stmt.arg == 'union':
            # Union types will be handled inline
            python_type = self.get_python_type(type_stmt)
            fd.write(f'{name} = {python_type}\n\n')
            self.processed_typedefs[stmt.arg] = name
        else:
            # Simple type alias
            python_type = self.get_python_type(type_stmt)
            fd.write(f'{name} = {python_type}\n\n')
            self.processed_typedefs[stmt.arg] = name

    def emit_grouping(self, stmt, fd):
        """Emit a grouping as a Pydantic model."""
        class_name = to_class_name(stmt.arg)

        if class_name in self.generated_classes:
            return

        self.generated_classes.add(class_name)

        # First pass: emit all nested container/list classes BEFORE the grouping class
        self._emit_nested_classes(stmt.substmts, fd, parent_path='')

        # Now emit the grouping class
        fd.write(f'class {class_name}(BaseModel):')
        desc = get_description(stmt)
        if desc:
            fd.write(f'\n    """{desc}"""\n')
        else:
            fd.write('\n')

        # Add config (populate_by_name allows using YANG names with hyphens)
        if self.ctx.opts.pydantic_strict:
            fd.write('    model_config = ConfigDict(strict=True, populate_by_name=True)\n')
        else:
            fd.write('    model_config = ConfigDict(populate_by_name=True)\n')
        fd.write('\n')

        # Track choices for validator generation
        # Format: {choice_name: {case_name: [field_names]}}
        choices = {}

        # Second pass: emit fields (without emitting nested classes)
        has_fields = False
        for child in stmt.substmts:
            if child.keyword in ('leaf', 'leaf-list', 'container', 'list', 'choice', 'uses'):
                self.emit_field(child, fd, indent='    ', parent_path='', emit_nested=False, choices=choices)
                has_fields = True

        if not has_fields:
            fd.write('    pass\n')
        else:
            # Generate validators for choices
            self._emit_choice_validators(choices, fd, indent='    ')

        fd.write('\n\n')

    def _emit_nested_classes(self, stmts, fd, parent_path=''):
        """Recursively emit all nested container/list classes from statements.

        This is used to emit nested classes BEFORE the parent class definition,
        ensuring proper Python class ordering.
        """
        for child in stmts:
            if child.keyword == 'container':
                container_class = to_class_name(child.arg)
                if container_class not in self.generated_classes:
                    if parent_path:
                        nested_path = f"{parent_path}/{child.arg}"
                    else:
                        nested_path = f"/{child.arg}"
                    self.emit_class(child, fd, schema_path=nested_path)
            elif child.keyword == 'list':
                list_class = to_class_name(child.arg)
                if list_class not in self.generated_classes:
                    if parent_path:
                        nested_path = f"{parent_path}/{child.arg}"
                    else:
                        nested_path = f"/{child.arg}"
                    self.emit_class(child, fd, schema_path=nested_path)
            elif child.keyword == 'uses':
                # Recursively handle uses statements - they may contain containers/lists
                grouping_name = child.arg
                grouping_stmt = self._resolve_grouping(grouping_name)
                if grouping_stmt:
                    self._emit_nested_classes(grouping_stmt.substmts, fd, parent_path)
            elif child.keyword == 'choice':
                # Handle choice cases - they may contain containers/lists
                for case in child.substmts:
                    if case.keyword == 'case':
                        self._emit_nested_classes(case.substmts, fd, parent_path)

    def emit_class(self, stmt, fd, schema_path=None):
        """Emit a container or list as a Pydantic model."""
        class_name = to_class_name(stmt.arg)

        if class_name in self.generated_classes:
            return

        self.generated_classes.add(class_name)

        # Build schema path for this node
        if schema_path is None:
            # Top-level container/list
            if hasattr(self.current_module, 'i_prefix'):
                schema_path = f"/{self.current_module.i_prefix}:{stmt.arg}"
            else:
                schema_path = f"/{stmt.arg}"

        # First pass: emit all nested container/list classes
        for child in stmt.substmts:
            if child.keyword == 'container':
                container_class = to_class_name(child.arg)
                if container_class not in self.generated_classes:
                    # Build path with prefix for matching augments
                    if schema_path:
                        if hasattr(self.current_module, 'i_prefix'):
                            nested_path = f"{schema_path}/{self.current_module.i_prefix}:{child.arg}"
                        else:
                            nested_path = f"{schema_path}/{child.arg}"
                    else:
                        nested_path = f"/{child.arg}"
                    self.emit_class(child, fd, schema_path=nested_path)
            elif child.keyword == 'list':
                list_class = to_class_name(child.arg)
                if list_class not in self.generated_classes:
                    # Build path with prefix for matching augments
                    if schema_path:
                        if hasattr(self.current_module, 'i_prefix'):
                            nested_path = f"{schema_path}/{self.current_module.i_prefix}:{child.arg}"
                        else:
                            nested_path = f"{schema_path}/{child.arg}"
                    else:
                        nested_path = f"/{child.arg}"
                    self.emit_class(child, fd, schema_path=nested_path)

        # Check for augmented nested classes
        if schema_path in self.augments:
            for aug_module, aug_stmt in self.augments[schema_path]:
                for aug_child in aug_stmt.substmts:
                    if aug_child.keyword == 'container':
                        container_class = to_class_name(aug_child.arg)
                        if container_class not in self.generated_classes:
                            nested_path = f"{schema_path}/{aug_child.arg}"
                            self.emit_class(aug_child, fd, schema_path=nested_path)
                    elif aug_child.keyword == 'list':
                        list_class = to_class_name(aug_child.arg)
                        if list_class not in self.generated_classes:
                            nested_path = f"{schema_path}/{aug_child.arg}"
                            self.emit_class(aug_child, fd, schema_path=nested_path)

        # Now emit this class
        fd.write(f'class {class_name}(BaseModel):')
        desc = get_description(stmt)
        if desc:
            fd.write(f'\n    """{desc}"""\n')
        else:
            fd.write('\n')

        # Add config (populate_by_name allows using YANG names with hyphens)
        if self.ctx.opts.pydantic_strict:
            fd.write('    model_config = ConfigDict(strict=True, populate_by_name=True)\n')
        else:
            fd.write('    model_config = ConfigDict(populate_by_name=True)\n')
        fd.write('\n')

        # Track choices for validator generation
        # Format: {choice_name: {case_name: [field_names]}}
        choices = {}

        # Second pass: emit fields (without emitting nested classes)
        has_fields = False
        for child in stmt.substmts:
            if child.keyword in ('leaf', 'leaf-list', 'container', 'list', 'choice', 'uses'):
                self.emit_field(child, fd, indent='    ', parent_path=schema_path, emit_nested=False, choices=choices)
                has_fields = True

        # Apply augments to this node
        if schema_path in self.augments:
            fd.write(f'    # Augmented fields from: {schema_path}\n')
            for aug_module, aug_stmt in self.augments[schema_path]:
                for aug_child in aug_stmt.substmts:
                    if aug_child.keyword in ('leaf', 'leaf-list', 'container', 'list', 'choice', 'uses'):
                        self.emit_field(aug_child, fd, indent='    ', parent_path=schema_path, emit_nested=False, choices=choices)
                        has_fields = True

        if not has_fields:
            fd.write('    pass\n')
        else:
            # Generate validators for choices
            self._emit_choice_validators(choices, fd, indent='    ')

        fd.write('\n\n')

    def emit_field(self, stmt, fd, indent='', parent_path='', emit_nested=True, in_choice=False, choices=None):
        """Emit a field in a Pydantic model.

        Args:
            in_choice: If True, all mandatory fields will be made optional since
                      only one choice case is active at a time.
            choices: Dict to track choice-to-case-to-fields mapping for validators.
        """
        if choices is None:
            choices = {}

        if stmt.keyword == 'uses':
            # Expand the uses statement by emitting grouping fields
            grouping_name = stmt.arg
            grouping_stmt = self._resolve_grouping(grouping_name)

            if grouping_stmt:
                fd.write(f'{indent}# Expanded from uses: {grouping_name}\n')
                for child in grouping_stmt.substmts:
                    if child.keyword in ('leaf', 'leaf-list', 'container', 'list', 'choice', 'uses'):
                        self.emit_field(child, fd, indent=indent, parent_path=parent_path, emit_nested=emit_nested, in_choice=in_choice, choices=choices)
            else:
                fd.write(f'{indent}# uses: {grouping_name} (grouping not found)\n')
            return

        if stmt.keyword == 'choice':
            # Handle choice by emitting a discriminator field and all case options
            choice_name = to_field_name(stmt.arg)

            # Collect all case names and track fields
            case_names = []
            case_fields = {}  # Map case_name -> [field_names]

            for case in stmt.substmts:
                if case.keyword == 'case':
                    case_names.append(case.arg)
                    # Collect all fields that will be generated for this case
                    case_fields[case.arg] = self._collect_case_fields(case)

            if case_names:
                # Emit discriminator field with Literal type
                literal_values = ', '.join([f'"{name}"' for name in case_names])
                fd.write(f'{indent}# Choice: {stmt.arg} (discriminator field)\n')
                fd.write(f'{indent}{choice_name}_case: Optional[Literal[{literal_values}]] = Field(default=None, description="Active case for choice {stmt.arg}")\n')

                # Emit fields for each case
                for case in stmt.substmts:
                    if case.keyword == 'case':
                        case_desc = get_description(case)
                        if case_desc:
                            fd.write(f'{indent}# Case: {case.arg} - {case_desc}\n')
                        else:
                            fd.write(f'{indent}# Case: {case.arg}\n')

                        # Emit all fields for this case
                        for child in case.substmts:
                            # Only emit data definition statements, skip metadata like description
                            # Fields in choice cases should be optional (in_choice=True)
                            if child.keyword in ('leaf', 'leaf-list', 'container', 'list', 'choice', 'uses'):
                                self.emit_field(child, fd, indent, parent_path, emit_nested, in_choice=True, choices=choices)

                # Store choice information for validator generation
                choices[choice_name] = case_fields
            else:
                # Fallback to simple comment if no cases found
                fd.write(f'{indent}# choice: {stmt.arg}\n')
            return

        field_name = to_field_name(stmt.arg)

        # Check if mandatory (for leaves)
        is_mandatory = False
        if stmt.keyword == 'leaf':
            mandatory = stmt.search_one('mandatory')
            is_mandatory = mandatory and mandatory.arg == 'true'
            # If inside a choice, all fields are optional since only one case is active
            if in_choice:
                is_mandatory = False

        # Get type
        if stmt.keyword == 'leaf':
            type_stmt = stmt.search_one('type')
            python_type = self.get_python_type(type_stmt) if type_stmt else 'Any'

            if not is_mandatory:
                python_type = f'Optional[{python_type}]'

        elif stmt.keyword == 'leaf-list':
            type_stmt = stmt.search_one('type')
            item_type = self.get_python_type(type_stmt) if type_stmt else 'Any'
            python_type = f'List[{item_type}]'

        elif stmt.keyword == 'container':
            container_class = to_class_name(stmt.arg)
            python_type = f'Optional[{container_class}]'
            # Only emit nested container class if emit_nested is True
            if emit_nested and container_class not in self.generated_classes:
                # Build schema path for nested container
                if parent_path:
                    nested_path = f"{parent_path}/{stmt.arg}"
                else:
                    nested_path = f"/{stmt.arg}"
                fd.write('\n')
                self.emit_class(stmt, fd, schema_path=nested_path)

        elif stmt.keyword == 'list':
            list_class = to_class_name(stmt.arg)
            python_type = f'List[{list_class}]'
            # Only emit nested list class if emit_nested is True
            if emit_nested and list_class not in self.generated_classes:
                # Build schema path for nested list
                if parent_path:
                    nested_path = f"{parent_path}/{stmt.arg}"
                else:
                    nested_path = f"/{stmt.arg}"
                fd.write('\n')
                self.emit_class(stmt, fd, schema_path=nested_path)
        else:
            python_type = 'Any'

        # Build Field() parameters
        field_params = []

        # Add alias if YANG name has hyphens
        yang_name = stmt.arg
        if '-' in yang_name:
            field_params.append(f'alias="{yang_name}"')

        # Add description
        desc = get_description(stmt)
        if desc:
            # Escape quotes in description
            desc = desc.replace('"', '\\"')
            field_params.append(f'description="{desc}"')

        # Add default value
        default_stmt = stmt.search_one('default')
        if default_stmt and stmt.keyword == 'leaf':
            default_val = default_stmt.arg
            # Try to format the default appropriately
            type_stmt = stmt.search_one('type')
            if type_stmt:
                if type_stmt.arg in ('int8', 'int16', 'int32', 'int64', 'uint8', 'uint16', 'uint32', 'uint64'):
                    field_params.append(f'default={default_val}')
                elif type_stmt.arg == 'boolean':
                    field_params.append(f'default={default_val.capitalize()}')
                else:
                    field_params.append(f'default="{default_val}"')
        elif not is_mandatory if stmt.keyword == 'leaf' else True:
            if stmt.keyword in ('leaf-list', 'list'):
                field_params.append('default_factory=list')
            elif not is_mandatory:
                field_params.append('default=None')

        # Write the field
        if field_params:
            fd.write(f'{indent}{field_name}: {python_type} = Field({", ".join(field_params)})\n')
        else:
            fd.write(f'{indent}{field_name}: {python_type}\n')

    def get_python_type(self, type_stmt):
        """Convert YANG type to Python/Pydantic type."""
        if not type_stmt:
            return 'Any'

        yang_type = type_stmt.arg

        # Check if it's a typedef we've processed
        if yang_type in self.processed_typedefs:
            return self.processed_typedefs[yang_type]

        # Map YANG built-in types to Python types
        type_map = {
            'int8': 'int',
            'int16': 'int',
            'int32': 'int',
            'int64': 'int',
            'uint8': 'int',
            'uint16': 'int',
            'uint32': 'int',
            'uint64': 'int',
            'decimal64': 'float',
            'string': 'str',
            'boolean': 'bool',
            'binary': 'bytes',
            'empty': 'bool',
            'enumeration': 'str',
            'bits': 'str',
            'leafref': 'str',
            'identityref': 'str',
            'instance-identifier': 'str',
        }

        if yang_type in type_map:
            return type_map[yang_type]

        # Handle union types
        if yang_type == 'union':
            union_types = []
            for t in type_stmt.substmts:
                if t.keyword == 'type':
                    union_types.append(self.get_python_type(t))
            if union_types:
                return f'Union[{", ".join(union_types)}]'
            return 'Any'

        # Default to Any for unknown types
        return 'Any'

    def _get_field_name_for_tracking(self, stmt):
        """Get the field name(s) that will be generated for a statement.

        Returns a single field name, or None if the statement doesn't generate a field.
        """
        if stmt.keyword in ('leaf', 'leaf-list', 'container', 'list'):
            return to_field_name(stmt.arg)
        elif stmt.keyword == 'uses':
            # For uses, we would need to recursively expand, but for simplicity
            # we'll handle this by recursively collecting fields
            return None
        elif stmt.keyword == 'choice':
            # Choices don't generate a field (only their discriminator and cases do)
            return None
        return None

    def _collect_case_fields(self, case_stmt):
        """Recursively collect all field names that will be generated for a case.

        Returns a list of field names.
        """
        fields = []
        for child in case_stmt.substmts:
            if child.keyword in ('leaf', 'leaf-list', 'container', 'list'):
                fields.append(to_field_name(child.arg))
            elif child.keyword == 'uses':
                # Expand the uses statement
                grouping_name = child.arg
                grouping_stmt = self._resolve_grouping(grouping_name)
                if grouping_stmt:
                    fields.extend(self._collect_grouping_fields(grouping_stmt))
            # Note: nested choices are handled separately
        return fields

    def _collect_grouping_fields(self, grouping_stmt):
        """Recursively collect all field names from a grouping.

        Returns a list of field names.
        """
        fields = []
        for child in grouping_stmt.substmts:
            if child.keyword in ('leaf', 'leaf-list', 'container', 'list'):
                fields.append(to_field_name(child.arg))
            elif child.keyword == 'uses':
                # Recursively expand uses
                nested_grouping_name = child.arg
                nested_grouping_stmt = self._resolve_grouping(nested_grouping_name)
                if nested_grouping_stmt:
                    fields.extend(self._collect_grouping_fields(nested_grouping_stmt))
            # Note: choices in groupings are handled separately
        return fields

    def _emit_choice_validators(self, choices, fd, indent='    '):
        """Generate model validators for choice mutual exclusivity.

        Args:
            choices: Dict mapping choice_name -> {case_name: [field_names]}
            fd: File descriptor to write to
            indent: Indentation string
        """
        if not choices:
            return

        fd.write('\n')
        for choice_name, case_fields in choices.items():
            # Generate validator name
            validator_name = f'validate_{choice_name}_exclusivity'

            fd.write(f'{indent}@model_validator(mode="after")\n')
            fd.write(f'{indent}def {validator_name}(self):\n')
            fd.write(f'{indent}    """Validate mutual exclusivity of {choice_name} cases."""\n')

            # Track which cases have fields set
            fd.write(f'{indent}    set_cases = []\n')

            for case_name, field_list in case_fields.items():
                if not field_list:
                    continue

                # Build condition to check if any field from this case is set
                field_checks = ' or '.join([f'self.{field} is not None' for field in field_list])
                fd.write(f'{indent}    if {field_checks}:\n')
                fd.write(f'{indent}        set_cases.append("{case_name}")\n')

            # Check for mutual exclusivity
            fd.write(f'{indent}    if len(set_cases) > 1:\n')
            fd.write(f'{indent}        raise ValueError(\n')
            fd.write(f'{indent}            f"Choice {choice_name} violation: multiple cases set: {{set_cases}}. "\n')
            fd.write(f'{indent}            f"Only one case can be active at a time."\n')
            fd.write(f'{indent}        )\n')
            fd.write(f'{indent}    return self\n')


def get_description(stmt):
    """Extract description from a YANG statement."""
    desc_stmt = stmt.search_one('description')
    if desc_stmt:
        # Clean up description text
        desc = desc_stmt.arg.strip()
        # Replace newlines with spaces for inline comments
        desc = ' '.join(desc.split())
        return desc
    return None


def to_class_name(name):
    """Convert YANG name to Python class name (PascalCase)."""
    # Replace hyphens and underscores with spaces, then title case
    parts = name.replace('-', ' ').replace('_', ' ').split()
    return ''.join(word.capitalize() for word in parts)


def to_field_name(name):
    """Convert YANG name to Python field name (snake_case)."""
    # Replace hyphens with underscores
    return name.replace('-', '_')


def to_enum_name(name):
    """Convert YANG enum value to Python enum name (UPPER_CASE)."""
    # Replace hyphens and spaces with underscores, then upper case
    return name.replace('-', '_').replace(' ', '_').upper()
