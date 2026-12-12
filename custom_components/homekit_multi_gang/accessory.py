"""HAP structure only: one accessory, several independently named Switch services."""

from __future__ import annotations

from collections.abc import Callable

from pyhap.accessory import Accessory, Bridge
from pyhap.characteristic import CharacteristicError
from pyhap.const import CATEGORY_SWITCH, HAP_SERVER_STATUS
from pyhap.accessory_driver import AccessoryDriver

from .const import GROUP_AID, NAME, VERSION


class PrivatePairingBridge(Bridge):
    """Don't print the pairing secret into Home Assistant's stdout log."""

    def setup_message(self) -> None:
        """The config entry creates an HA notification instead."""


class MultiGangAccessory(Accessory):
    """Equal sibling switches, not an all-on/all-off group or multiple accessories."""

    category = CATEGORY_SWITCH

    def __init__(self, driver, name: str, serial: str, members: list[dict],
                 write: Callable[[str, bool], None], service_ids: dict | None = None):
        super().__init__(driver, name, aid=GROUP_AID)
        self.set_info_service(manufacturer="Home Assistant community", model=NAME,
                              serial_number=serial, firmware_revision=VERSION)
        self.on_chars = {}
        self.confirmed: dict[str, bool | None] = {}
        self.last_known: dict[str, bool] = {}
        self._service_ids = service_ids or {}
        reserved = [iid for record in self._service_ids.values() for iid in record.values()]
        if reserved:
            # Removed members stay in the ledger, so a new gang cannot inherit their ids.
            self.iid_manager.counter = max(self.iid_manager.counter, max(reserved))
        for member in members:
            self._add_switch(member, write)
        # Reserve label IDs once so they stay fixed through unpair/re-pair and upgrades.
        self._configured_names = []
        for member in members:
            service = self.on_chars[member["entity_id"]].service
            label = member["name"]
            configured = driver.loader.get_char("ConfiguredName")
            configured.set_value(label, should_notify=False)
            configured.broker = self
            stored = self._service_ids.get(member["entity_id"])
            if stored is not None:
                iid = stored["configured_name"]
                self.iid_manager.counter = max(self.iid_manager.counter, iid)
            else:
                iid = self.iid_manager.get_iid_for_obj(configured)
            self._configured_names.append((service, configured, iid, label))
        self.labels_published = False
        # Names are part of the first pairing response. A later schema change is
        # what left Apple Home showing Switch, Switch 2, and so on.
        self.set_labels_published(True)

    def _add_switch(self, member: dict, write: Callable[[str, bool], None]) -> None:
        """Add one Switch, reusing saved ids when this entity has been published before."""
        entity_id = member["entity_id"]
        stored = self._service_ids.get(entity_id)
        if stored is None:
            service = self.add_preload_service("Switch", chars=["Name"], unique_id=entity_id)
        else:
            queue = [stored["service"], stored["on"], stored["name"]]
            original = self.iid_manager.get_iid_for_obj

            def get_iid_for_obj(obj, _queue=queue, _original=original):
                if _queue:
                    iid = _queue.pop(0)
                    self.iid_manager.counter = max(self.iid_manager.counter, iid)
                    return iid
                return _original(obj)

            self.iid_manager.get_iid_for_obj = get_iid_for_obj
            try:
                service = self.add_preload_service("Switch", chars=["Name"], unique_id=entity_id)
            finally:
                self.iid_manager.get_iid_for_obj = original
        service.configure_char("Name", value=member["name"])
        on = service.configure_char("On", setter_callback=self._setter(entity_id, write))
        on.set_value(False, should_notify=False)
        self.on_chars[entity_id] = on
        self.confirmed[entity_id] = None
        self.last_known[entity_id] = False

    def service_ids(self) -> dict[str, dict[str, int]]:
        """Return the ids currently assigned to each gang, keyed by entity id."""
        exported = {}
        for entity_id, on in self.on_chars.items():
            service = on.service
            chars = {char.display_name: self.iid_manager.get_iid(char) for char in service.characteristics}
            configured = next(iid for svc, _char, iid, _label in self._configured_names if svc is service)
            exported[entity_id] = {
                "service": self.iid_manager.get_iid(service),
                "on": chars["On"],
                "name": chars["Name"],
                "configured_name": configured,
            }
        return exported

    def set_labels_published(self, publish: bool) -> bool:
        """Change only the trailing label characteristics, not existing services or On IIDs."""
        if self.labels_published == publish:
            return False
        for service, configured, iid, label in self._configured_names:
            if publish:
                configured.set_value(label, should_notify=False)
                service.add_characteristic(configured)
                self.iid_manager.iids[configured] = iid
                self.iid_manager.objs[iid] = configured
            else:
                service.characteristics.remove(configured)
                self.iid_manager.remove_obj(configured)
        self.labels_published = publish
        return True

    def _setter(self, entity_id, write):
        def setter(value):
            try:
                write(entity_id, bool(value))
            except Exception as err:
                # pyhap assigns the requested value before calling its setter.
                # Restore the last confirmed state if the command cannot be queued.
                self.on_chars[entity_id].set_value(self.last_known[entity_id])
                raise CharacteristicError("Entity command rejected") from err
        return setter

    def sync(self, entity_id: str, value: bool | None, *, notify: bool = True) -> None:
        """Server-originated set_value never invokes the client-write callback."""
        self.confirmed[entity_id] = value
        if value is not None:
            self.last_known[entity_id] = value
            self.on_chars[entity_id].set_value(value, should_notify=notify)
        else:
            self.on_chars[entity_id].set_value(self.last_known[entity_id], should_notify=notify)

    def unavailable_iids(self) -> set[int]:
        return {self.iid_manager.get_iid(self.on_chars[entity_id])
                for entity_id, value in self.confirmed.items() if value is None}


class MultiGangDriver(AccessoryDriver):
    """Use standard HAP pairing and report per-switch communication errors."""

    group: MultiGangAccessory | None = None
    pairing_changed: Callable[[], None] | None = None

    def get_characteristics(self, char_ids):
        result = super().get_characteristics(char_ids)
        if self.group is not None:
            unavailable = self.group.unavailable_iids()
            for characteristic in result["characteristics"]:
                if characteristic["aid"] == GROUP_AID and characteristic["iid"] in unavailable:
                    characteristic.pop("value", None)
                    characteristic["status"] = HAP_SERVER_STATUS.SERVICE_COMMUNICATION_FAILURE
        return result

    def pair(self, client_username_bytes, client_public, client_permissions):
        success = super().pair(client_username_bytes, client_public, client_permissions)
        if success and self.pairing_changed:
            self.pairing_changed()
        return success

    def unpair(self, client_uuid):
        super().unpair(client_uuid)
        if self.pairing_changed:
            self.pairing_changed()
