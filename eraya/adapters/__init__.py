from .base import BaseAdapter, AdapterResult, AdapterError
from .twilio_adapter import TwilioAdapter
from .bhashini_adapter import BhashiniAdapter
from .maps_adapter import MapsAdapter
from .ipfs_adapter import IPFSAdapter
from .gemini_adapter import GeminiAdapter
from .india112_adapter import India112Adapter
from .opencellid_adapter import OpenCellIDAdapter
from .digilocker_adapter import DigiLockerAdapter
from .edaakhil_adapter import EDaakhilAdapter
from .upi_adapter import UPIAdapter

__all__ = [
    "BaseAdapter", "AdapterResult", "AdapterError",
    "TwilioAdapter", "BhashiniAdapter", "MapsAdapter",
    "IPFSAdapter", "GeminiAdapter", "India112Adapter",
    "OpenCellIDAdapter", "DigiLockerAdapter", "EDaakhilAdapter", "UPIAdapter",
]
