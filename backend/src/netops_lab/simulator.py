from uuid import uuid4

from .models import (
    Device,
    DeviceStatus,
    DeviceType,
    EventSeverity,
    Fault,
    FaultRequest,
    Incident,
    Interface,
    LabEvent,
    Link,
)


class LabSimulator:
    """Deterministic in-memory lab. It never communicates with real devices."""

    def __init__(self) -> None:
        self.reset()

    @staticmethod
    def _id() -> str:
        return str(uuid4())

    def reset(self) -> None:
        self.devices = {
            "rtr-core": Device(id="rtr-core", name="Core Router", name_ar="الموجّه الأساسي", type=DeviceType.ROUTER,
                role="WAN edge and core routing", role_ar="بوابة الشبكة الخارجية والتوجيه الأساسي", site="HQ", site_ar="المقر الرئيسي", cpu_percent=28, memory_percent=42,
                interfaces=[Interface(id="eth0", name="WAN", name_ar="الشبكة الخارجية"), Interface(id="eth1", name="LAN", name_ar="الشبكة الداخلية"),
                            Interface(id="eth2", name="DMZ", name_ar="المنطقة منزوعة الثقة")]),
            "sw-dist": Device(id="sw-dist", name="Distribution Switch", name_ar="مبدّل التوزيع", type=DeviceType.SWITCH,
                role="Campus distribution", role_ar="توزيع الشبكة الداخلية", site="HQ", site_ar="المقر الرئيسي", cpu_percent=19, memory_percent=36,
                interfaces=[Interface(id="gi1", name="Uplink to core", name_ar="وصلة إلى الموجّه الأساسي"),
                            Interface(id="gi2", name="Access uplink", name_ar="وصلة الوصول"),
                            Interface(id="gi3", name="Server uplink", name_ar="وصلة الخوادم")]),
            "fw-edge": Device(id="fw-edge", name="Edge Firewall", name_ar="جدار الحماية الطرفي", type=DeviceType.FIREWALL,
                role="Perimeter security gateway", role_ar="بوابة أمن محيط الشبكة", site="HQ", site_ar="المقر الرئيسي", cpu_percent=51, memory_percent=63,
                interfaces=[Interface(id="wan0", name="Outside", name_ar="خارجي"), Interface(id="lan0", name="Inside", name_ar="داخلي")]),
            "srv-app": Device(id="srv-app", name="Application Server", name_ar="خادم التطبيقات", type=DeviceType.SERVER,
                role="Internal application service", role_ar="خدمة التطبيقات الداخلية", site="HQ / Server room", site_ar="المقر الرئيسي / غرفة الخوادم", cpu_percent=34,
                memory_percent=58, interfaces=[Interface(id="nic0", name="Production NIC", name_ar="بطاقة شبكة الإنتاج")]),
            "srv-dns": Device(id="srv-dns", name="DNS Server", name_ar="خادم DNS", type=DeviceType.SERVER,
                role="Internal name resolution", role_ar="خدمة تحليل أسماء النطاقات الداخلية", site="HQ / Server room", site_ar="المقر الرئيسي / غرفة الخوادم", cpu_percent=17,
                memory_percent=31, interfaces=[Interface(id="nic0", name="Production NIC", name_ar="بطاقة شبكة الإنتاج")]),
        }
        self.links = {
            "lnk-core-dist": Link(id="lnk-core-dist", source="rtr-core", target="sw-dist",
                source_interface="eth1", target_interface="gi1", latency_ms=1.4),
            "lnk-core-fw": Link(id="lnk-core-fw", source="rtr-core", target="fw-edge",
                source_interface="eth0", target_interface="wan0", latency_ms=2.1),
            "lnk-dist-app": Link(id="lnk-dist-app", source="sw-dist", target="srv-app",
                source_interface="gi3", target_interface="nic0", latency_ms=0.8),
            "lnk-dist-dns": Link(id="lnk-dist-dns", source="sw-dist", target="srv-dns",
                source_interface="gi2", target_interface="nic0", latency_ms=0.9),
        }
        self.faults: dict[str, Fault] = {}
        self.events = [LabEvent(id=self._id(), severity=EventSeverity.INFO, category="system",
                                message="Lab initialized with baseline topology.",
                                message_ar="تم تهيئة المختبر بالطوبولوجيا الأساسية.")]
        self.incidents: dict[str, Incident] = {}

    def snapshot(self) -> dict:
        return {
            "devices": [d.model_dump(mode="json") for d in self.devices.values()],
            "links": [l.model_dump(mode="json") for l in self.links.values()],
            "faults": [f.model_dump(mode="json") for f in self.faults.values() if f.active],
        }

    def inject(self, request: FaultRequest) -> Fault:
        device = self.devices.get(request.target_id)
        if device is None:
            raise ValueError("Target device does not exist.")
        if request.fault_type == "interface_down" and (
            not request.interface_id
            or not any(i.id == request.interface_id for i in device.interfaces)
        ):
            raise ValueError("A valid interface_id is required.")
        if request.fault_type == "packet_loss" and (request.value is None or request.value > 100):
            raise ValueError("packet_loss value must be between 0 and 100.")
        if request.fault_type == "high_latency" and (request.value is None or request.value > 60000):
            raise ValueError("high_latency value must be between 0 and 60000 ms.")

        fault = Fault(id=self._id(), target_id=request.target_id, fault_type=request.fault_type,
                      interface_id=request.interface_id, value=request.value)
        self.faults[fault.id] = fault
        self._apply_fault(fault)
        severity = EventSeverity.CRITICAL if request.fault_type == "device_down" else EventSeverity.WARNING
        fault_labels_ar = {
            "device_down": "توقف الجهاز",
            "interface_down": "تعطل الواجهة",
            "packet_loss": "فقد الحزم",
            "high_latency": "ارتفاع زمن الاستجابة",
        }
        fault_label_ar = fault_labels_ar[request.fault_type]
        self._event(severity, "fault", f"Simulated {request.fault_type} on {request.target_id}.",
                    request.target_id, f"تمت محاكاة {fault_label_ar} على الجهاز {request.target_id}.")
        incident = Incident(id=self._id(), title=request.fault_type.replace("_", " ").title(),
            description=f"Simulated fault affecting {request.target_id}.",
            title_ar=fault_label_ar,
            description_ar=f"عطل محاكى يؤثر على الجهاز {request.target_id}.",
            severity=severity, device_id=request.target_id)
        self.incidents[incident.id] = incident
        self._event(EventSeverity.WARNING, "incident", f"Incident opened: {incident.title}.",
                    request.target_id)
        return fault

    def _apply_fault(self, fault: Fault) -> None:
        device = self.devices[fault.target_id]
        if fault.fault_type == "device_down":
            device.status = DeviceStatus.OFFLINE
            for interface in device.interfaces:
                interface.status = "down"
        elif fault.fault_type == "interface_down":
            for interface in device.interfaces:
                if interface.id == fault.interface_id:
                    interface.status = "down"
        elif fault.fault_type == "packet_loss":
            for link in self.links.values():
                if fault.target_id in {link.source, link.target}:
                    link.packet_loss_percent = max(link.packet_loss_percent, fault.value or 0)
        elif fault.fault_type == "high_latency":
            for link in self.links.values():
                if fault.target_id in {link.source, link.target}:
                    link.latency_ms = max(link.latency_ms, fault.value or 0)
        self._recalculate()

    def _recalculate(self) -> None:
        for device in self.devices.values():
            if device.status != DeviceStatus.OFFLINE:
                device.status = (DeviceStatus.DEGRADED if any(i.status == "down" for i in device.interfaces)
                                 else DeviceStatus.ONLINE)
        for link in self.links.values():
            endpoints = (self.devices[link.source], self.devices[link.target])
            link.status = "up" if all(d.status == DeviceStatus.ONLINE for d in endpoints) else "down"

    def resolve(self, fault_id: str) -> Fault | None:
        fault = self.faults.get(fault_id)
        if not fault or not fault.active:
            return None
        self.reset()
        return fault

    def _event(self, severity: EventSeverity, category: str, message: str,
               device_id: str | None = None, message_ar: str | None = None) -> None:
        if message_ar is None and category == "incident":
            message_ar = "تم فتح حادثة جديدة مرتبطة بالعطل المحاكى."
        self.events.insert(0, LabEvent(id=self._id(), severity=severity, category=category,
                                       message=message, message_ar=message_ar, device_id=device_id))
        self.events = self.events[:200]

    def record_addon_event(self, category: str, message: str, device_id: str | None = None) -> None:
        """Append a bounded informational event from an optional in-process add-on."""
        if category not in {"traffic", "security", "training"}:
            raise ValueError("Unsupported add-on event category.")
        message_ar = {
            "Synthetic internal traffic generation started.": "بدأ توليد حركة مرور اصطناعية داخل المختبر.",
            "Synthetic internal traffic generation stopped.": "تم إيقاف توليد حركة المرور الاصطناعية داخل المختبر.",
        }.get(message)
        self._event(EventSeverity.INFO, category, message, device_id, message_ar)

    def list_events(self) -> list[LabEvent]:
        return self.events

    def list_incidents(self) -> list[Incident]:
        return list(self.incidents.values())
