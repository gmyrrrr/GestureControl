"""Show a camera preview on other macOS desktops without taking focus."""

import AppKit as A
import cv2


class SpacePreview:
    def __init__(self, root, cfg):
        self.root = root
        self.cfg = cfg
        self.home = None
        self.panel = None
        self.away = False
        self.last = -1.0
        self.pending = None
        self.notice_until = 0.0

    def locate(self):
        windows = A.NSApplication.sharedApplication().windows()
        self.home = next((w for w in windows if w.title() == self.root.title()), None)
        if self.home is not None:
            self.maximize()

    def return_home(self):
        if self.home is None:
            self.locate()
        if self.home is not None:
            self.hide()
            self.home.deminiaturize_(None)
            A.NSApplication.sharedApplication().activateIgnoringOtherApps_(True)
            self.home.makeKeyAndOrderFront_(None)
            self.maximize()

    def maximize(self):
        if (
            self.cfg["maximize"]
            and self.home.screen()
            and not self.home.isMiniaturized()
        ):
            self.home.setFrame_display_(self.home.screen().visibleFrame(), True)

    def create(self):
        width = self.cfg["preview_width"]
        height = round(width * 9 / 16)
        rect = A.NSMakeRect(0, 0, width, height + 86)
        panel = A.NSPanel.alloc().initWithContentRect_styleMask_backing_defer_(
            rect, A.NSWindowStyleMaskNonactivatingPanel, A.NSBackingStoreBuffered, False
        )
        panel.setReleasedWhenClosed_(False)
        panel.setHidesOnDeactivate_(False)
        panel.setIgnoresMouseEvents_(True)
        panel.setLevel_(A.NSStatusWindowLevel)
        panel.setCollectionBehavior_(
            A.NSWindowCollectionBehaviorCanJoinAllSpaces
            | A.NSWindowCollectionBehaviorFullScreenAuxiliary
            | A.NSWindowCollectionBehaviorStationary
            | A.NSWindowCollectionBehaviorIgnoresCycle
        )
        panel.setBackgroundColor_(
            A.NSColor.colorWithSRGBRed_green_blue_alpha_(0.06, 0.08, 0.12, 1)
        )
        self.video = A.NSImageView.alloc().initWithFrame_(
            A.NSMakeRect(0, 86, width, height)
        )
        self.video.setImageScaling_(A.NSImageScaleProportionallyUpOrDown)
        panel.contentView().addSubview_(self.video)
        self.labels = []
        for i in range(4):
            label = A.NSTextField.labelWithString_("")
            label.setFrame_(A.NSMakeRect(10, 63 - i * 19, width - 20, 18))
            label.setFont_(A.NSFont.systemFontOfSize_(12))
            label.setTextColor_(
                A.NSColor.systemTealColor() if i == 0 else A.NSColor.whiteColor()
            )
            panel.contentView().addSubview_(label)
            self.labels.append(label)
        self.panel = panel

    def show(self, image, frame, ctrl):
        if self.panel is None:
            self.create()
        if not self.panel.isVisible():
            bounds = A.NSScreen.mainScreen().visibleFrame()
            self.panel.setFrameTopLeftPoint_(
                (
                    A.NSMaxX(bounds) - 14 - self.cfg["preview_width"],
                    A.NSMaxY(bounds) - 14,
                )
            )
            self.panel.orderFrontRegardless()
        if frame.now - self.last < 0.065:
            return
        self.last = frame.now
        camera = frame.camera if frame.camera is not None else image
        h, w = camera.shape[:2]
        width = self.cfg["preview_width"]
        small = cv2.resize(
            camera, (width, round(h * width / w)), interpolation=cv2.INTER_AREA
        )
        ok, encoded = cv2.imencode(".jpg", small, [cv2.IMWRITE_JPEG_QUALITY, 82])
        if ok:
            data = A.NSData.dataWithBytes_length_(encoded.tobytes(), encoded.size)
            self.video.setImage_(A.NSImage.alloc().initWithData_(data))
        modes = ctrl.cfg["modes"]
        selected = ctrl.candidate or ctrl.mode
        action = " · ".join(
            ctrl.cfg["bindings"][k]["description"] for k in sorted(frame.active)
        )
        if "desktop" in frame.active:
            fraction = ctrl.intent.swipe_fraction
            action = f"Swipe {abs(fraction):.0%} · {action}"
        if ctrl.away and "desktop" not in frame.active:
            action = "Left fist clicks · double right fist returns"
        lines = [
            f"{selected}   {modes[selected]['title']}   "
            + (f"{ctrl.progress:.0%}" if ctrl.candidate else ""),
            f"Left   {frame.left_pose}      Right   {frame.pose}",
            "Gestures paused"
            if ctrl.paused
            else action
            or ctrl.intent.detail
            or "Use your left hand alone to switch modes",
            ctrl.status,
        ]
        for label, line in zip(self.labels, lines):
            label.setStringValue_(line)

    def update(self, image, frame, ctrl):
        if self.home is None:
            self.locate()
            if self.home is None:
                return
        away = not self.home.isOnActiveSpace()
        if away != self.away:
            self.pending = None
            self.notice_until = 0.0
            if not away:
                self.hide()
                self.maximize()
            self.away = away
        if (
            ctrl.intent.sent.get("desktop") == frame.now
            and "desktop" in frame.active
            and not away
        ):
            self.pending = frame.now
        if self.pending is not None and frame.now - self.pending > 1.1:
            self.pending = None
            self.notice_until = frame.now + 3
        if frame.now < self.notice_until and ctrl.armed:
            ctrl.feedback = (
                "Desktop unchanged · check Ctrl + arrow keys in Mission Control"
            )
        if away and self.cfg["preview"]:
            self.show(image, frame, ctrl)

    def hide(self):
        if self.panel is not None:
            self.panel.orderOut_(None)

    def close(self):
        if self.panel is not None:
            self.panel.close()
            self.panel = None
