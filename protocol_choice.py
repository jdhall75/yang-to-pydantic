"""Auto-generated Pydantic models from YANG modules."""

from typing import Optional, List, Union, Any, Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator
from enum import Enum


# Module: protocol-choice
# Prefix: proto
# Example module demonstrating choice/case statements for protocol selection.

class TransportType(str, Enum):
    """Transport reliability type"""
    # Reliable transport
    RELIABLE = "reliable"
    # Unreliable transport
    UNRELIABLE = "unreliable"


class Connection(BaseModel):
    """Connection configuration"""
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(description="Connection name")
    # Choice: protocol (discriminator field)
    protocol_case: Optional[Literal["tcp", "udp", "http", "websocket"]] = Field(default=None, description="Active case for choice protocol")
    # Case: tcp - TCP protocol configuration
    tcp_port: Optional[int] = Field(alias="tcp-port", description="TCP port number", default=8080)
    tcp_keepalive: Optional[bool] = Field(alias="tcp-keepalive", description="Enable TCP keepalive", default=True)
    tcp_timeout: Optional[int] = Field(alias="tcp-timeout", description="TCP timeout in seconds", default=30)
    # Case: udp - UDP protocol configuration
    udp_port: Optional[int] = Field(alias="udp-port", description="UDP port number", default=8080)
    udp_broadcast: Optional[bool] = Field(alias="udp-broadcast", description="Enable UDP broadcast", default=False)
    # Case: http - HTTP protocol configuration
    http_url: Optional[str] = Field(alias="http-url", description="HTTP URL", default=None)
    http_method: Optional[str] = Field(alias="http-method", description="HTTP method", default="GET")
    # Choice: security (discriminator field)
    security_case: Optional[Literal["basic-auth", "token-auth"]] = Field(default=None, description="Active case for choice security")
    # Case: basic-auth - Basic authentication
    username: Optional[str] = Field(description="Username", default=None)
    password: Optional[str] = Field(description="Password", default=None)
    # Case: token-auth - Token-based authentication
    token: Optional[str] = Field(description="Authentication token", default=None)
    token_type: Optional[str] = Field(alias="token-type", description="Token type", default="Bearer")
    # Case: websocket - WebSocket protocol configuration
    ws_url: Optional[str] = Field(alias="ws-url", description="WebSocket URL", default=None)
    ws_protocol: Optional[str] = Field(alias="ws-protocol", description="WebSocket sub-protocol", default=None)
    enabled: Optional[bool] = Field(description="Whether the connection is enabled", default=True)
    retry_count: Optional[int] = Field(alias="retry-count", description="Number of connection retry attempts", default=3)

    @model_validator(mode="after")
    def validate_security_exclusivity(self):
        """Validate mutual exclusivity of security cases."""
        set_cases = []
        if self.username is not None or self.password is not None:
            set_cases.append("basic-auth")
        if self.token is not None or self.token_type is not None:
            set_cases.append("token-auth")
        if len(set_cases) > 1:
            raise ValueError(
                f"Choice security violation: multiple cases set: {set_cases}. "
                f"Only one case can be active at a time."
            )
        return self
    @model_validator(mode="after")
    def validate_protocol_exclusivity(self):
        """Validate mutual exclusivity of protocol cases."""
        set_cases = []
        if self.tcp_port is not None or self.tcp_keepalive is not None or self.tcp_timeout is not None:
            set_cases.append("tcp")
        if self.udp_port is not None or self.udp_broadcast is not None:
            set_cases.append("udp")
        if self.http_url is not None or self.http_method is not None:
            set_cases.append("http")
        if self.ws_url is not None or self.ws_protocol is not None:
            set_cases.append("websocket")
        if len(set_cases) > 1:
            raise ValueError(
                f"Choice protocol violation: multiple cases set: {set_cases}. "
                f"Only one case can be active at a time."
            )
        return self


class Endpoint(BaseModel):
    """Simple endpoint with choice"""
    model_config = ConfigDict(populate_by_name=True)

    # Choice: address-type (discriminator field)
    address_type_case: Optional[Literal["ipv4", "ipv6", "hostname"]] = Field(default=None, description="Active case for choice address-type")
    # Case: ipv4
    ipv4_address: Optional[str] = Field(alias="ipv4-address", description="IPv4 address", default=None)
    # Case: ipv6
    ipv6_address: Optional[str] = Field(alias="ipv6-address", description="IPv6 address", default=None)
    # Case: hostname
    hostname: Optional[str] = Field(description="DNS hostname", default=None)
    port: int = Field(description="Port number")

    @model_validator(mode="after")
    def validate_address_type_exclusivity(self):
        """Validate mutual exclusivity of address_type cases."""
        set_cases = []
        if self.ipv4_address is not None:
            set_cases.append("ipv4")
        if self.ipv6_address is not None:
            set_cases.append("ipv6")
        if self.hostname is not None:
            set_cases.append("hostname")
        if len(set_cases) > 1:
            raise ValueError(
                f"Choice address_type violation: multiple cases set: {set_cases}. "
                f"Only one case can be active at a time."
            )
        return self


