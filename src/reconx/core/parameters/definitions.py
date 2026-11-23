"""
Universal Tool Parameter Definitions and Data Models for ReconX V3.0.0.
Stage 5: Standardized parameter schemas, control mappings, serializations, and constraints.
"""

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class ParameterType(str, Enum):
    BOOLEAN = "boolean"
    STRING = "string"
    INTEGER = "integer"
    DECIMAL = "decimal"
    ENUM = "enum"
    MULTI_ENUM = "multi_enum"
    STRING_LIST = "string_list"
    INTEGER_LIST = "integer_list"
    FILE = "file"
    DIRECTORY = "directory"
    DURATION = "duration"
    SIZE = "size"
    URL = "url"
    CIDR = "cidr"
    IP_ADDRESS = "ip_address"
    POSITIONAL = "positional"
    KEY_VALUE = "key_value"
    REPEATED_FLAG = "repeated_flag"
    SECRET = "secret"


class ParameterControl(str, Enum):
    TOGGLE = "toggle"
    TEXT = "text"
    NUMBER = "number"
    DROPDOWN = "dropdown"
    MULTI_SELECT = "multi_select"
    REPEATABLE_INPUT = "repeatable_input"
    REPEATABLE_NUMBER = "repeatable_number"
    PATH_INPUT = "path_input"
    UNIT_INPUT = "unit_input"
    URL_INPUT = "url_input"
    CIDR_INPUT = "cidr_input"
    ADDRESS_INPUT = "address_input"
    KEY_VALUE_INPUT = "key_value_input"
    MASKED_INPUT = "masked_input"


class ParameterSerialization(str, Enum):
    BOOLEAN_SWITCH = "boolean_switch"
    INVERSE_BOOLEAN_SWITCH = "inverse_boolean_switch"
    FLAG_VALUE_SPACE = "flag_value_space"
    FLAG_VALUE_EQUALS = "flag_value_equals"
    FLAG_VALUE_ATTACHED = "flag_value_attached"
    POSITIONAL = "positional"
    REPEATED_FLAG = "repeated_flag"
    COMMA_SEPARATED = "comma_separated"
    BOOLEAN_EXPLICIT_VALUE = "boolean_explicit_value"


class ParameterGroup(str, Enum):
    GENERAL = "general"
    DISCOVERY = "discovery"
    TARGET = "target"
    NETWORK = "network"
    TIMING = "timing"
    OUTPUT = "output"
    AUTHENTICATION = "authentication"
    ADVANCED = "advanced"
    PROBE = "probe"
    FILTER = "filter"


class ParameterDefinition(BaseModel):
    """Authoritative definition for an individual tool argument/option."""

    parameter_id: str
    tool_id: str
    name: str
    description: str
    long_flag: str | None = None
    short_flag: str | None = None
    param_type: ParameterType
    control: ParameterControl
    group: ParameterGroup = ParameterGroup.GENERAL
    default: Any = None
    required: bool = False
    allowed_values: list[str] | None = None
    min_value: float | None = None
    max_value: float | None = None
    pattern: str | None = None
    serialization: ParameterSerialization = ParameterSerialization.FLAG_VALUE_SPACE
    dependencies: list[str] = Field(default_factory=list)
    conflicts: list[str] = Field(default_factory=list)
    min_tool_version: str | None = None
    max_tool_version: str | None = None
    is_secret: bool = False
    risk_level: str = "safe"  # safe, low, medium, high, prohibited
    is_supported: bool = True
    unsupported_reason: str | None = None
    position: int | None = None  # for positional arguments


class ToolParameterSchema(BaseModel):
    """Complete parameter schema and metadata catalog for a specific tool."""

    tool_id: str
    tool_name: str
    version: str = "3.0.0"
    parameters: dict[str, ParameterDefinition] = Field(default_factory=dict)
    groups: list[str] = Field(default_factory=list)
    total_parameters: int = 0
    boolean_count: int = 0
    non_boolean_count: int = 0
    supported_count: int = 0
    unsupported_count: int = 0
    is_retired: bool = False
