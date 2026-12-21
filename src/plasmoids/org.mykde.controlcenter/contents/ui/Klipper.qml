/*
 * Klipper, the clipboard's history, for as long as the Control Center is on the bar.
 *
 * In Plasma 6 Klipper is no program of its own: it lives inside plasmashell for as long as some
 * object of its QML module holds it (Klipper::self() is a weak singleton, klipper/klipper.cpp), and
 * the tray's clipboard widget was what held it. With that widget moved into the Control Center,
 * nothing did: the history stopped recording, Meta+V did nothing and org.kde.klipper left the bus
 * (2026-12-21, the user: "Clipboard History does nothing"). Holding one KlipperInterface here keeps
 * Klipper running as the widget did: recording, its shortcuts (Meta+V) and its D-Bus service, which
 * the Clipboard History row calls. A file of its own, read through a Loader, so a Plasma update
 * that moves this private module empties the row's action, not the Control Center.
 */
import QtQuick
import org.kde.plasma.private.clipboard as Private

Private.KlipperInterface {}
