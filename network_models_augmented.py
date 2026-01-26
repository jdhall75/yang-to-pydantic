"""Auto-generated Pydantic models from YANG modules."""

from typing import Optional, List, Union, Any, Literal
from pydantic import BaseModel, Field, ConfigDict, model_validator
from enum import Enum


# Module: network-common
# Prefix: net-common
# Common definitions for network configuration. This module provides reusable groupings.

class Ipv4AddressConfig(BaseModel):
    """IPv4 address configuration parameters"""
    model_config = ConfigDict(populate_by_name=True)

    address: str = Field(description="IPv4 address in dotted-quad notation")
    netmask: str = Field(description="Network mask in dotted-quad notation")
    gateway: Optional[str] = Field(description="Default gateway address", default=None)


class CommonMetadata(BaseModel):
    """Common metadata for all network objects"""
    model_config = ConfigDict(populate_by_name=True)

    name: str = Field(description="Human-readable name")
    description: Optional[str] = Field(description="Detailed description", default=None)
    enabled: Optional[bool] = Field(description="Administrative status", default=True)


class BandwidthLimits(BaseModel):
    """Bandwidth limitation settings"""
    model_config = ConfigDict(populate_by_name=True)

    max_upload: Optional[int] = Field(alias="max-upload", description="Maximum upload speed in Mbps", default=None)
    max_download: Optional[int] = Field(alias="max-download", description="Maximum download speed in Mbps", default=None)


# Module: network-interface
# Prefix: net-if
# Network interface configuration module

class InterfaceType(str, Enum):
    """Type of network interface"""
    # Ethernet interface
    ETHERNET = "ethernet"
    # Wireless interface
    WIFI = "wifi"
    # Loopback interface
    LOOPBACK = "loopback"
    # Virtual interface
    VIRTUAL = "virtual"


class Ipv4(BaseModel):
    """IPv4 configuration"""
    model_config = ConfigDict(populate_by_name=True)

    # Expanded from uses: net-common:ipv4-address-config
    address: str = Field(description="IPv4 address in dotted-quad notation")
    netmask: str = Field(description="Network mask in dotted-quad notation")
    gateway: Optional[str] = Field(description="Default gateway address", default=None)
    dhcp_enabled: Optional[bool] = Field(alias="dhcp-enabled", description="Use DHCP for address assignment", default=False)
    # Augmented fields from: /net-if:interfaces/net-if:interface/net-if:ipv4
    dns_search_domain: Optional[str] = Field(alias="dns-search-domain", description="DNS search domain", default=None)
    dns_suffixes: List[str] = Field(alias="dns-suffixes", description="DNS suffix list for name resolution", default_factory=list)


class Qos(BaseModel):
    """Quality of Service settings"""
    model_config = ConfigDict(populate_by_name=True)

    # Expanded from uses: net-common:bandwidth-limits
    max_upload: Optional[int] = Field(alias="max-upload", description="Maximum upload speed in Mbps", default=None)
    max_download: Optional[int] = Field(alias="max-download", description="Maximum download speed in Mbps", default=None)
    priority: Optional[int] = Field(description="Interface priority level", default=0)
    # Augmented fields from: /net-if:interfaces/net-if:interface/net-if:qos
    traffic_shaping: Optional[bool] = Field(alias="traffic-shaping", description="Enable traffic shaping", default=False)
    burst_size: Optional[int] = Field(alias="burst-size", description="Burst size in kilobytes", default=None)


class Statistics(BaseModel):
    """Interface statistics"""
    model_config = ConfigDict(populate_by_name=True)

    packets_sent: Optional[int] = Field(alias="packets-sent", description="Number of packets sent", default=0)
    packets_received: Optional[int] = Field(alias="packets-received", description="Number of packets received", default=0)
    bytes_sent: Optional[int] = Field(alias="bytes-sent", description="Total bytes sent", default=0)
    bytes_received: Optional[int] = Field(alias="bytes-received", description="Total bytes received", default=0)
    errors: Optional[int] = Field(description="Number of errors encountered", default=0)


class Interface(BaseModel):
    """Individual network interface"""
    model_config = ConfigDict(populate_by_name=True)

    # Expanded from uses: net-common:common-metadata
    name: str = Field(description="Human-readable name")
    description: Optional[str] = Field(description="Detailed description", default=None)
    enabled: Optional[bool] = Field(description="Administrative status", default=True)
    type: InterfaceType = Field(description="Interface type")
    mac_address: Optional[str] = Field(alias="mac-address", description="MAC address", default=None)
    mtu: Optional[int] = Field(description="Maximum transmission unit", default=1500)
    ipv4: Optional[Ipv4] = Field(description="IPv4 configuration", default=None)
    qos: Optional[Qos] = Field(description="Quality of Service settings", default=None)
    dns_servers: List[str] = Field(alias="dns-servers", description="DNS server addresses", default_factory=list)
    # Augmented fields from: /net-if:interfaces/net-if:interface
    statistics: Optional[Statistics] = Field(description="Interface statistics", default=None)
    last_status_change: Optional[str] = Field(alias="last-status-change", description="Timestamp of last status change (ISO 8601)", default=None)


class Interfaces(BaseModel):
    """Network interfaces configuration"""
    model_config = ConfigDict(populate_by_name=True)

    interface: List[Interface] = Field(description="Individual network interface", default_factory=list)


# Module: network-extensions
# Prefix: net-ext
# Extensions to network interface module using augments. This demonstrates how augments add fields to existing structures.

