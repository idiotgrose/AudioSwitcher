from ctypes import HRESULT, c_int, c_wchar_p
import traceback
import comtypes
from comtypes import CLSCTX_ALL, COMMETHOD, GUID
from logger import append_log
from pycaw.constants import ERole
from pycaw.pycaw import AudioUtilities


def get_audio_devices():
  """Returns (playback_dict, recording_dict) mapping {FriendlyName: DeviceID}."""
  comtypes.CoInitialize()
  playback = {}
  recording = {}
  try:
    for dev in AudioUtilities.GetAllDevices():
      dev_id = getattr(dev, "id", None) or getattr(dev, "Id", None)
      state = getattr(dev, "state", None)
      state_val = getattr(state, "value", state)
      name = getattr(dev, "FriendlyName", None)
      if not dev_id or state_val != 1 or not name:
        continue
      id_str = str(dev_id)
      if id_str.startswith("{0.0.0."):
        playback[name] = id_str
      elif id_str.startswith("{0.0.1."):
        recording[name] = id_str
  except Exception:
    append_log(f"Error listing devices:\n{traceback.format_exc()}")
  return playback, recording


def get_default_playback_id():
  """Returns the DeviceID string of the current default Windows playback device."""
  comtypes.CoInitialize()
  try:
    speakers = AudioUtilities.GetSpeakers()
  except Exception:
    append_log(
        f"Error getting default playback device:\n{traceback.format_exc()}"
    )
    return ""
  device_id = getattr(speakers, "id", None)
  return str(device_id) if device_id else ""


def switch_to_device(device_id: str):
  """Sets the given device ID as default for Console, Multimedia, and Communications."""
  if not device_id:
    return False
  comtypes.CoInitialize()
  try:
    if hasattr(AudioUtilities, "SetDefaultDevice"):
      AudioUtilities.SetDefaultDevice(
          device_id,
          roles=[ERole.eConsole, ERole.eMultimedia, ERole.eCommunications],
      )
      return True

    class IPolicyConfig(comtypes.IUnknown):
      _iid_ = GUID("{f8679f50-850a-41cf-9c72-430f290290c8}")
      _methods_ = [
          COMMETHOD([], HRESULT, "GetMixFormat"),
          COMMETHOD([], HRESULT, "GetDeviceFormat"),
          COMMETHOD([], HRESULT, "ResetDeviceFormat"),
          COMMETHOD([], HRESULT, "SetDeviceFormat"),
          COMMETHOD([], HRESULT, "GetProcessingPeriod"),
          COMMETHOD([], HRESULT, "SetProcessingPeriod"),
          COMMETHOD([], HRESULT, "GetShareMode"),
          COMMETHOD([], HRESULT, "SetShareMode"),
          COMMETHOD([], HRESULT, "GetPropertyValue"),
          COMMETHOD([], HRESULT, "SetPropertyValue"),
          COMMETHOD(
              [],
              HRESULT,
              "SetDefaultEndpoint",
              (["in"], c_wchar_p, "wszDeviceId"),
              (["in"], c_int, "role"),
          ),
          COMMETHOD([], HRESULT, "SetEndpointVisibility"),
      ]

    policy_config = comtypes.CoCreateInstance(
        GUID("{870af99c-171d-4f9e-af0d-e63df40c2bc9}"),
        interface=IPolicyConfig,
        clsctx=CLSCTX_ALL,
    )
    for role in (0, 1, 2):
      policy_config.SetDefaultEndpoint(device_id, role)
    return True
  except Exception:
    append_log(f"Switch error:\n{traceback.format_exc()}")
    return False