"""Auto-generated Pydantic models from YANG modules."""

from typing import Optional, List, Union, Any, Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator
from enum import Enum


# Module: example-server
# Prefix: srv
# Example YANG module demonstrating server configuration. This module defines data models for server management.

class ServerState(str, Enum):
    """Server operational state"""
    # Server is running
    RUNNING = "running"
    # Server is stopped
    STOPPED = "stopped"
    # Server is in maintenance mode
    MAINTENANCE = "maintenance"


PortNumber = int

class ConnectionParams(BaseModel):
    """Common connection parameters"""
    model_config = ConfigDict(populate_by_name=True)

    host: str = Field(description="Hostname or IP address")
    port: Optional[PortNumber] = Field(description="Port number", default="8080")
    timeout: Optional[int] = Field(description="Connection timeout in seconds", default=30)


class Database(BaseModel):
    """Database connection settings"""
    model_config = ConfigDict(populate_by_name=True)

    # Expanded from uses: connection-params
    host: str = Field(description="Hostname or IP address")
    port: Optional[PortNumber] = Field(description="Port number", default="8080")
    timeout: Optional[int] = Field(description="Connection timeout in seconds", default=30)
    database_name: str = Field(alias="database-name", description="Name of the database")
    ssl_enabled: Optional[bool] = Field(alias="ssl-enabled", description="Enable SSL/TLS connection", default=False)


class Endpoints(BaseModel):
    """API endpoints configuration"""
    model_config = ConfigDict(populate_by_name=True)

    path: Optional[str] = Field(description="Endpoint path", default=None)
    method: Optional[str] = Field(description="HTTP method", default=None)
    rate_limit: Optional[int] = Field(alias="rate-limit", description="Rate limit (requests per minute)", default=None)


class ServerConfig(BaseModel):
    """Server configuration container"""
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(description="Server name")
    enabled: Optional[bool] = Field(description="Whether the server is enabled", default=True)
    state: Optional[ServerState] = Field(description="Current server state", default=None)
    database: Optional[Database] = Field(description="Database connection settings", default=None)
    endpoints: List[Endpoints] = Field(description="API endpoints configuration", default_factory=list)
    allowed_ips: List[str] = Field(alias="allowed-ips", description="List of allowed IP addresses", default_factory=list)
    max_connections: Optional[int] = Field(alias="max-connections", description="Maximum number of concurrent connections", default=1000)


