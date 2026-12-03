// SPDX-License-Identifier: GPL-2.0-or-later
//
// Tablet behaviour for the GNOME Shell 50 on-screen keyboard. Line numbers
// refer to js/ui/keyboard.js of gnome-shell 50.1.
//
// Width: Keyboard._setActiveLevel() (1688) hands the key grid's column:row
// ratio to an AspectContainer, whose vfunc_allocate() (64) narrows the box to
// that ratio and centres it. The height is fixed by Keyboard._relayout()
// (1624) to a third of a landscape monitor, so on a 3392x2400 panel the keys
// take only the middle of the screen. The grid is homogeneous and expands
// (KeyContainer, 81), so a ratio no box can reach leaves the allocation
// untouched and the keys widen to the full keyboard.
//
// Suggestion row: the keyboard height is fixed, so an extra row shrinks every
// key. The word-suggestion row (Suggestions, 121) and the editing row share one
// slot of the same height (stylesheet.css): the editing row while there are no
// words, the words in its place while there are, spread over the whole width.
//
// Held keys: a key with a keyval (the arrows of the stock layouts) sends
// press and release together when the finger lifts (Key._release, 312), so
// holding it does nothing. Here the press goes out on touch-down and the
// release on lift through the same virtual keyboard; key repeat then comes
// from the normal keyboard repeat of the client, with no timer here.
//
// Modifiers: _setActiveLevel() calls _disableAllModifiers() (1684) on every
// level change, so tapping Shift after a latched Ctrl drops the Ctrl. The
// latched modifiers are kept across level changes within one layout.
//
// Input method: with an input-method focus KeyboardController.commit() (2063)
// hands the typed text straight to the application unless the GNOME input
// source is an IBus engine, so an input method that is not a GNOME input
// source (Fcitx 5, which serves the IBus protocol in IBus's place) never sees
// a key. Each character is offered to the running input method as a key
// (InputMethod.handleVirtualKey, js/misc/inputMethod.js 375), as the stock
// code does for IBus sources; what the input method does not take goes
// through the stock commit. Key presses on the virtual device are not used for
// this: Mutter drops a keyval that has no key in the current layout, so £, é
// or ü from the extended keys would be lost. Without an input-method focus or
// with modifiers held, the stock commit sends key presses as before.
//
// Editing row: Esc, Tab, select all, cut, copy, paste and a clipboard
// history. Keys act on release and stop every press, release and touch
// event, as the stock keys do (Key._makeKey, 368); an event that reaches the
// stage moves key focus and Keyboard._onKeyFocusChanged() (1364) closes the
// keyboard. Key focus that lands inside the keyboard box or the clipboard
// menu is ignored the way the stock code ignores its extended-key popups, so
// neither the editing keys nor the menu close the keyboard. In terminals, where Ctrl+C interrupts the running
// program, copy and paste use Ctrl+Shift+C/V. The history is collected from
// Meta.Selection owner changes, held in memory only (at most HISTORY_SIZE
// entries), can be cleared together with the clipboard, and is dropped when
// the extension is disabled; the extension does not run on the lock screen.
//
// Terminal layout: Keyboard._updateLayout() (1388) switches to the
// "-extended" layouts, the only ones with arrow keys, when the content
// purpose is TERMINAL (1413). The purpose comes from Main.inputMethod
// (KeyboardController._onPurposeHintsChanged, 2011), i.e. text-input-v3; a
// terminal that talks to an input method through its GTK/Qt module never
// reports it. Text fields therefore get the terminal layout, except fields
// whose purpose has its own keyboard: digits, number, phone, e-mail and URL
// keep the stock layouts (1397-1406), and a PIN field gets the digits one.
// _updateLayout() appends every modifier key to _modifierKeys (1539) and
// never clears it, so after a rebuild _setModifierEnabled() (1562) touches
// destroyed buttons; the map is emptied before each rebuild.
//
// Windows above the keyboard: the shell slides the focused window up only
// when the application reported a cursor rectangle through the input method
// (setCursorLocation, 1230; _animateWindow from _animateShow, 1774), which
// applications that use Fcitx5 never do, so the keyboard covers the bottom
// of the window. When the show animation has finished
// (_animateShowComplete, 1791) the keyboard is tracked as chrome that
// affects the struts (js/ui/layout.js trackChrome, 909; _updateRegions,
// 1070), so the work area ends above it and maximized windows shrink. The
// tracking ends when the hide animation starts (_animateHide, 1797), because
// a struts actor stays a strut while hidden (layout.js:873).
//
// Candidates: the input method's candidate window is drawn by the kimpanel
// system extension, the same one the hardware keyboard uses.
//
// Stuck highlight in modal dialogs (password prompts): the keyboard gets its
// events through KeyboardManager.maybeHandleEvent() (1153), which needs an
// actor under the event. The LEAVE that ends a touch has none (see the
// piano-osk-guard extension), so the key keeps its :hover style. Hover is
// cleared on release, as Key.cancel() (328) does.
//
// Automatic capitals: _updateLevelFromHints() (1306) switches to the shift
// level on the application's content hints (upper case, title case, start of
// a sentence). Only its other half is kept: an unlatched Shift drops back to
// lower case after one key (1360).
//
// Caps Lock: the extended layouts have a levelSwitch key with the icon
// osk-caps-lock-symbolic, but the stock handler latches only when
// key.level === 1 (keyboard.js:1500) while the layouts say "shift", so it never
// latches. Here it latches the shift level, and only the Caps Lock key gets
// the "latched" highlight; the stock _setCurrentLevelLatched() (1600), which
// highlights the Shift keys and changes their icon, is not called.
// The long press on lower-case Shift that latched before (1524-1529) is
// removed; Caps Lock is the only way to latch.
//
// Language menu: the stock menu (LanguageSelectionPopup, 158, opened by
// _popupLanguageMenu, 1576) lists GNOME input sources, which are XKB layouts
// or IBus engines only, so Fcitx 5 input methods never appear. When Fcitx 5
// runs, the input methods of its current group are read from
// org.fcitx.Fcitx.Controller1 (CurrentInputMethodGroup, InputMethodGroupInfo,
// AvailableInputMethods), put on top of the stock entries and switched with
// SetCurrentIM. The stock entries stay as they are.
//
// Grabs: a GrabHelper modal grab (app folder dialog, panel menus) adds a
// click gesture that calls ungrab({isUser: true}) for any tap outside the
// grabbed actor (js/ui/grabHelper.js 154-161), although the same grab
// already forwards the event to the on-screen keyboard (178). Tapping a key
// while renaming an app folder therefore closes the folder dialog
// (appDisplay.js 2872). A user ungrab caused by a press or tap inside the
// visible keyboard is ignored.
//
// Clipboard history: text offered with the x-kde-passwordManagerHint type set
// to "secret" (password managers such as KeePassXC) is not recorded.
import Clutter from 'gi://Clutter';
import Gio from 'gi://Gio';
import GLib from 'gi://GLib';
import GObject from 'gi://GObject';
import Meta from 'gi://Meta';
import St from 'gi://St';

import {Extension} from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';
import {getInputSourceManager} from 'resource:///org/gnome/shell/ui/status/keyboard.js';
import * as PopupMenu from 'resource:///org/gnome/shell/ui/popupMenu.js';
import {Keyboard} from 'resource:///org/gnome/shell/ui/keyboard.js';
import {GrabHelper} from 'resource:///org/gnome/shell/ui/grabHelper.js';

// Larger than any real width:height, so AspectContainer never narrows the box.
const FILL_RATIO = 1e6;
const HISTORY_SIZE = 10;
const LABEL_CHARS = 40;

// Window classes / application IDs whose select all, copy and paste are
// Ctrl+Shift+A/C/V. Matched as substrings, case-insensitively, so that
// "org.gnome.Ptyxis", "Gnome-terminal" or "org.gnome.Console" all match.
const TERMINAL_PATTERN =
    /term|ptyxis|console|kgx|kitty|alacritty|foot|ghostty|wezterm|konsole|tilix|blackbox/i;

const EDIT_KEYS = [
    {label: 'Esc', keyval: Clutter.KEY_Escape},
    {label: 'Tab', keyval: Clutter.KEY_Tab},
    {label: 'Select all', ctrl: Clutter.KEY_a, terminal: Clutter.KEY_A},
    {label: 'Cut', ctrl: Clutter.KEY_x, terminal: Clutter.KEY_C},
    {label: 'Copy', ctrl: Clutter.KEY_c, terminal: Clutter.KEY_C},
    {label: 'Paste', ctrl: Clutter.KEY_v, terminal: Clutter.KEY_V},
    {label: 'Clipboard', history: true},
];

function controller() {
    return Main.keyboard._keyboard?._keyboardController ?? null;
}

function windowNames(window) {
    return [window.get_wm_class(), window.get_wm_class_instance(), window.get_sandboxed_app_id()]
        .filter(name => name);
}

function focusIsTerminal() {
    const window = global.display.focus_window;
    if (!window)
        return false;
    return windowNames(window).some(name => TERMINAL_PATTERN.test(name));
}

// Fields whose purpose has its own stock keyboard keep it; a PIN field gets
// the digits keyboard; every other field gets the terminal (arrow keys) one.
function layoutPurpose(purpose) {
    const Purpose = Clutter.InputContentPurpose;
    if (purpose === Purpose.PIN)
        return Purpose.DIGITS;
    if ([Purpose.DIGITS, Purpose.NUMBER, Purpose.PHONE, Purpose.EMAIL, Purpose.URL].includes(purpose))
        return purpose;
    return Purpose.TERMINAL;
}

function sendCombo(device, modifiers, keyval) {
    for (const modifier of modifiers)
        device.keyvalPress(modifier);
    device.keyvalPress(keyval);
    device.keyvalRelease(keyval);
    for (const modifier of [...modifiers].reverse())
        device.keyvalRelease(modifier);
}

const PASSWORD_HINT = 'x-kde-passwordManagerHint';

function callFcitx(method, params, callback) {
    Gio.DBus.session.call('org.fcitx.Fcitx5', '/controller',
        'org.fcitx.Fcitx.Controller1', method, params, null,
        Gio.DBusCallFlags.NO_AUTO_START, -1, null, (connection, result) => {
            let value;
            try {
                value = connection.call_finish(result).deepUnpack();
            } catch {
                return; // Fcitx 5 is not running
            }
            callback(value);
        });
}

// The input methods of Fcitx 5's current group, on top of the stock entries.
function addFcitxItems(menu) {
    if (!menu)
        return;
    let destroyed = false;
    menu.actor.connect('destroy', () => (destroyed = true));
    callFcitx('CurrentInputMethodGroup', null, ([group]) => {
        callFcitx('InputMethodGroupInfo', new GLib.Variant('(s)', [group]), ([, entries]) => {
            callFcitx('AvailableInputMethods', null, ([available]) => {
                callFcitx('CurrentInputMethod', null, ([current]) => {
                    if (destroyed || entries.length === 0)
                        return;
                    const names = new Map(available.map(([id, name]) => [id, name]));
                    menu.addMenuItem(new PopupMenu.PopupSeparatorMenuItem(), 0);
                    entries.forEach(([id], position) => {
                        const item = new PopupMenu.PopupMenuItem(names.get(id) || id);
                        item.can_focus = false;
                        item.setOrnament(id === current
                            ? PopupMenu.Ornament.DOT : PopupMenu.Ornament.NO_DOT);
                        item.connect('activate', () =>
                            callFcitx('SetCurrentIM', new GLib.Variant('(s)', [id]), () => {}));
                        menu.addMenuItem(item, position);
                    });
                });
            });
        });
    });
}

// A key that behaves like the stock keys: it consumes every press, release
// and touch event and acts once, on release.
function makeKey(label, onActivate, styleClass = '') {
    const button = new St.Button({
        label,
        style_class: `keyboard-key tablet-osk-edit-key ${styleClass}`,
        can_focus: false,
        x_expand: true,
    });
    button.connect('button-press-event', () => {
        button.add_style_pseudo_class('active');
        return Clutter.EVENT_STOP;
    });
    button.connect('button-release-event', () => {
        button.set_hover(false);
        button.remove_style_pseudo_class('active');
        onActivate();
        return Clutter.EVENT_STOP;
    });
    button.connect('touch-event', (actor, event) => {
        const type = event.type();
        if (type === Clutter.EventType.TOUCH_BEGIN) {
            button.add_style_pseudo_class('active');
        } else if (type === Clutter.EventType.TOUCH_END) {
            button.set_hover(false);
            button.remove_style_pseudo_class('active');
            onActivate();
        } else if (type === Clutter.EventType.TOUCH_CANCEL) {
            button.remove_style_pseudo_class('active');
        }
        return Clutter.EVENT_STOP;
    });
    return button;
}

// The keyboard binds its focus and panel-state handlers when it is built
// (keyboard.js 1291-1296), so a prototype change reaches only keyboards built
// afterwards. Rebuild the current one through the manager's own switch.
function rebuildKeyboard() {
    const manager = Main.keyboard;
    if (!manager._keyboard)
        return;
    manager._keyboard.setCursorLocation(null);
    manager._keyboard.destroy();
    manager._keyboard = null;
    manager._bottomDragGesture.enabled = true;
    manager._syncEnabled();
}

// _setupKeyboard() already tracks the keyboard as chrome (keyboard.js:1262)
// and a second trackChrome() throws, so the parameters are changed by
// untracking first. A destroyed keyboard is untracked by the layout manager
// itself (layout.js _trackActor, 962).
function retrack(keyboard, params) {
    Main.layoutManager.untrackChrome(keyboard);
    Main.layoutManager.trackChrome(keyboard, params);
}

function untrackStrut(keyboard) {
    if (!keyboard._tabletStrut)
        return;
    retrack(keyboard, {affectsStruts: false});
    keyboard._tabletStrut = false;
}

// Whether the event being processed is a pointer or touch event inside the
// shown keyboard. Coordinates are used rather than the event actor, which
// Clutter clears at the end of a touch sequence.
function currentEventOnKeyboard() {
    const event = Clutter.get_current_event();
    if (!event || !Main.keyboard.visible)
        return false;
    const type = event.type();
    if (![Clutter.EventType.BUTTON_PRESS, Clutter.EventType.BUTTON_RELEASE,
        Clutter.EventType.TOUCH_BEGIN, Clutter.EventType.TOUCH_END].includes(type))
        return false;
    const [x, y] = event.get_coords();
    const box = Main.layoutManager.keyboardBox;
    const [bx, by] = box.get_transformed_position();
    const [bw, bh] = box.get_transformed_size();
    return x >= bx && x < bx + bw && y >= by && y < by + bh;
}

// Same outside-touch handling as the shell's LanguageSelectionPopup (158):
// the keyboard is not a modal, so the menu closes itself.
class HistoryPopup extends PopupMenu.PopupMenu {
    constructor(sourceActor) {
        super(sourceActor, 0.5, St.Side.BOTTOM);
        sourceActor.connectObject('notify::mapped', () => {
            if (!sourceActor.is_mapped())
                this.close(true);
        }, this);
    }

    _onCapturedEvent(actor, event) {
        const target = global.stage.get_event_actor(event);
        if (target && (target === this.actor || this.actor.contains(target)))
            return Clutter.EVENT_PROPAGATE;
        const type = event.type();
        if (type === Clutter.EventType.BUTTON_RELEASE || type === Clutter.EventType.TOUCH_END)
            this.close(true);
        return Clutter.EVENT_STOP;
    }

    open(animate) {
        super.open(animate);
        global.stage.connectObject('captured-event', this._onCapturedEvent.bind(this), this);
    }

    close(animate) {
        super.close(animate);
        global.stage.disconnectObject(this);
    }

    destroy() {
        global.stage.disconnectObject(this);
        this.sourceActor.disconnectObject(this);
        super.destroy();
    }
}

export default class OskTabletExtension extends Extension {
    enable() {
        this._history = [];
        this._keyClass = null;
        this._keyOriginal = null;
        this._controllerClass = null;
        this._controllerCommit = null;
        this._popup = null;
        this._original = {
            setActiveLevel: Keyboard.prototype._setActiveLevel,
            relayout: Keyboard.prototype._relayout,
            onKeyFocusChanged: Keyboard.prototype._onKeyFocusChanged,
            ungrab: GrabHelper.prototype.ungrab,
            updateKeys: Keyboard.prototype._updateKeys,
            animateShowComplete: Keyboard.prototype._animateShowComplete,
            animateHide: Keyboard.prototype._animateHide,
            popupLanguageMenu: Keyboard.prototype._popupLanguageMenu,
            addRowKeys: Keyboard.prototype._addRowKeys,
            setCurrentLevelLatched: Keyboard.prototype._setCurrentLevelLatched,
            updateLevelFromHints: Keyboard.prototype._updateLevelFromHints,
        };
        const self = this;
        Keyboard.prototype._updateLevelFromHints = function (userInputHappened) {
            if (!this._latched && userInputHappened &&
                this._currentPage === this._layers['shift'])
                this._setActiveLevel('default');
        };
        Keyboard.prototype._addRowKeys = function (keys, layout, ...rest) {
            // _addRowKeys() returns nothing; collect the buttons as they are
            // appended, in the order of their key models.
            const buttons = [];
            const appendKey = layout.appendKey;
            layout.appendKey = (button, ...args) => {
                buttons.push(button);
                return appendKey.call(layout, button, ...args);
            };
            const emojiVisible = rest[0];
            const models = keys.filter(key => key.action !== 'emoji' || emojiVisible);
            self._original.addRowKeys.call(this, keys, layout, ...rest);
            delete layout.appendKey;

            layout.tabletCapsKeys ??= [];
            buttons.forEach((button, i) => {
                const key = models[i];
                if (key.action !== 'levelSwitch')
                    return;
                if (key.iconName === 'osk-shift-symbolic') {
                    GObject.signal_handlers_disconnect_matched(button, {signalId: 'long-press'});
                } else if (key.iconName === 'osk-caps-lock-symbolic') {
                    layout.tabletCapsKeys.push(button);
                    // Runs after the stock handler, which switched the level.
                    button.connect('released', () => this._setLatched(key.level === 'shift'));
                }
            });
        };
        Keyboard.prototype._setCurrentLevelLatched = function (layout, latched) {
            for (const key of layout.tabletCapsKeys ?? [])
                key.setLatched(latched);
        };
        Keyboard.prototype._popupLanguageMenu = function (...args) {
            self._original.popupLanguageMenu.apply(this, args);
            addFcitxItems(this._languagePopup);
        };
        Keyboard.prototype._animateShowComplete = function (...args) {
            self._original.animateShowComplete.apply(this, args);
            if (!this._tabletStrut) {
                retrack(this, {affectsStruts: true});
                this._tabletStrut = true;
            }
        };
        Keyboard.prototype._animateHide = function (...args) {
            untrackStrut(this);
            return self._original.animateHide.apply(this, args);
        };
        // keyboard.js:1641 — _updateKeys() reads the purpose from the controller.
        Keyboard.prototype._updateKeys = function (...args) {
            this._modifierKeys = new Map();
            this._updateLayout(this._keyboardController.getCurrentGroup(),
                layoutPurpose(this._keyboardController.purpose));
            this._setActiveLevel('default');
            return undefined;
        };
        Keyboard.prototype._onKeyFocusChanged = function (...args) {
            const focus = global.stage.key_focus;
            if (focus && (Main.layoutManager.keyboardBox.contains(focus) ||
                          self._popup?.actor.contains(focus)))
                return undefined;
            return self._original.onKeyFocusChanged.apply(this, args);
        };
        GrabHelper.prototype.ungrab = function (params, ...rest) {
            if (params?.isUser && currentEventOnKeyboard())
                return undefined;
            return self._original.ungrab.call(this, params, ...rest);
        };
        Keyboard.prototype._setActiveLevel = function (...args) {
            const kept = this._modifiers ? [...this._modifiers] : [];
            const sameLayout = this._currentPage != null && this._layers != null &&
                Object.values(this._layers).includes(this._currentPage);
            self._original.setActiveLevel.apply(this, args);
            if (sameLayout) {
                for (const keyval of kept)
                    this._setModifierEnabled(keyval, true);
            }
            self._fill(this);
            self._patchKeys(this);
        };
        Keyboard.prototype._relayout = function (...args) {
            self._original.relayout.apply(this, args);
            self._attach(this);
            self._patchController(this);
        };

        global.display.get_selection().connectObject('owner-changed',
            (selection, type) => {
                if (type === Meta.SelectionType.SELECTION_CLIPBOARD)
                    this._recordClipboard();
            }, this);

        rebuildKeyboard();
    }

    // Everything enable() changed is put back even if one step throws, so a
    // failure here never leaves the shell's keyboard patched.
    disable() {
        try {
            if (Main.keyboard._keyboard)
                untrackStrut(Main.keyboard._keyboard);
            this._popup?.destroy();
        } finally {
            this._popup = null;
            Keyboard.prototype._setActiveLevel = this._original.setActiveLevel;
            Keyboard.prototype._relayout = this._original.relayout;
            Keyboard.prototype._onKeyFocusChanged = this._original.onKeyFocusChanged;
            GrabHelper.prototype.ungrab = this._original.ungrab;
            Keyboard.prototype._updateKeys = this._original.updateKeys;
            Keyboard.prototype._animateShowComplete = this._original.animateShowComplete;
            Keyboard.prototype._animateHide = this._original.animateHide;
            Keyboard.prototype._popupLanguageMenu = this._original.popupLanguageMenu;
            Keyboard.prototype._addRowKeys = this._original.addRowKeys;
            Keyboard.prototype._updateLevelFromHints = this._original.updateLevelFromHints;
            Keyboard.prototype._setCurrentLevelLatched = this._original.setCurrentLevelLatched;
            this._original = null;
            if (this._keyClass) {
                Object.assign(this._keyClass.prototype, this._keyOriginal);
                this._keyClass = null;
                this._keyOriginal = null;
            }
            if (this._controllerClass) {
                this._controllerClass.prototype.commit = this._controllerCommit;
                this._controllerClass = null;
                this._controllerCommit = null;
            }
            global.display.get_selection().disconnectObject(this);
            this._history = null;
            rebuildKeyboard();
        }
    }

    _fill(keyboard) {
        const container = keyboard._aspectContainer;
        if (!container)
            return;
        container._ratio = FILL_RATIO;
        container.queue_relayout();
    }

    // KeyboardController is not exported; take its class from the instance.
    _patchController(keyboard) {
        const instance = keyboard._keyboardController;
        if (this._controllerClass || !instance)
            return;
        const proto = instance.constructor.prototype;
        this._controllerClass = instance.constructor;
        this._controllerCommit = proto.commit;
        const original = this._controllerCommit;
        proto.commit = async function (str, modifiers) {
            if (!Main.inputMethod.currentFocus || modifiers?.size > 0)
                return original.call(this, str, modifiers);
            for (const character of str) {
                const [keyval] = this._getKeyvalsFromString(character);
                /* eslint-disable no-await-in-loop */
                if (!keyval || !await Main.inputMethod.handleVirtualKey(keyval))
                    await original.call(this, character, modifiers);
                /* eslint-enable no-await-in-loop */
            }
            return undefined;
        };
    }

    // Key is not exported; take its class from a key of the current layout.
    _patchKeys(keyboard) {
        if (this._keyClass || !keyboard._layers)
            return;
        let key = null;
        for (const page of Object.values(keyboard._layers)) {
            key = page.get_children().find(child => child.keyButton && '_keyval' in child);
            if (key)
                break;
        }
        if (!key)
            return;
        const proto = key.constructor.prototype;
        this._keyClass = key.constructor;
        this._keyOriginal = {_press: proto._press, _release: proto._release, cancel: proto.cancel};
        const original = this._keyOriginal;
        proto._press = function (button, ...rest) {
            const device = controller();
            if (device && button === this.keyButton && this._keyval && !this._hasAction &&
                this._extendedKeys.length === 0) {
                device.keyvalPress(this._keyval);
                this._tabletHeld = device;
            }
            return original._press.call(this, button, ...rest);
        };
        proto._release = function (...args) {
            if (this._tabletHeld) {
                this._tabletHeld.keyvalRelease(this._keyval);
                this._tabletHeld = null;
                // The press already went out; skip the press+release pair.
                this._pressed = false;
            }
            args[0]?.set_hover(false);
            return original._release.apply(this, args);
        };
        proto.cancel = function (...args) {
            if (this._tabletHeld) {
                this._tabletHeld.keyvalRelease(this._keyval);
                this._tabletHeld = null;
            }
            return original.cancel.apply(this, args);
        };
    }

    _attach(keyboard) {
        if (keyboard._tabletEditBar || !keyboard._aspectContainer)
            return;

        const bar = new St.BoxLayout({style_class: 'tablet-osk-edit-bar', x_expand: true});
        for (const spec of EDIT_KEYS) {
            const key = makeKey(spec.label, () => {
                if (spec.history)
                    this._showHistory(key);
                else
                    this._activate(spec);
            });
            bar.add_child(key);
        }
        keyboard.insert_child_below(bar, keyboard._aspectContainer);
        keyboard._tabletEditBar = bar;

        const suggestions = keyboard._suggestions;
        if (suggestions) {
            const sync = () => {
                const composing = suggestions.get_n_children() > 0;
                suggestions.visible = composing;
                bar.visible = !composing;
            };
            // Stock: centred at its natural width (Suggestions._init, 125).
            suggestions.x_align = Clutter.ActorAlign.FILL;
            suggestions.x_expand = true;
            suggestions.connectObject('child-added', (box, child) => {
                if (child instanceof St.Button) {
                    child.x_expand = true;
                    child.add_style_class_name('keyboard-key');
                } else
                    child.y_align = Clutter.ActorAlign.CENTER;
                sync();
            }, 'child-removed', sync, this);
            sync();
        }
    }

    _activate(spec) {
        const device = controller();
        if (!device)
            return;
        if (spec.ctrl) {
            if (spec.terminal && focusIsTerminal())
                sendCombo(device, [Clutter.KEY_Control_L, Clutter.KEY_Shift_L], spec.terminal);
            else
                sendCombo(device, [Clutter.KEY_Control_L], spec.ctrl);
        } else {
            device.keyvalPress(spec.keyval);
            device.keyvalRelease(spec.keyval);
        }
    }

    _paste() {
        const device = controller();
        if (!device)
            return;
        if (focusIsTerminal())
            sendCombo(device, [Clutter.KEY_Control_L, Clutter.KEY_Shift_L], Clutter.KEY_V);
        else
            sendCombo(device, [Clutter.KEY_Control_L], Clutter.KEY_v);
    }

    _recordClipboard() {
        const clipboard = St.Clipboard.get_default();
        const type = St.ClipboardType.CLIPBOARD;
        const record = () => clipboard.get_text(type, (_clipboard, text) => {
            if (!this._history || !text)
                return;
            this._history = [text, ...this._history.filter(t => t !== text)].slice(0, HISTORY_SIZE);
        });
        if (!clipboard.get_mimetypes(type).includes(PASSWORD_HINT)) {
            record();
            return;
        }
        clipboard.get_content(type, PASSWORD_HINT, (_clipboard, bytes) => {
            const hint = bytes ? new TextDecoder().decode(bytes.get_data() ?? new Uint8Array()) : '';
            if (hint.trim() !== 'secret')
                record();
        });
    }

    _showHistory(button) {
        this._popup?.destroy();
        this._popup = new HistoryPopup(button);
        if (this._history.length === 0) {
            const item = this._popup.addAction('No copied text yet', () => {});
            item.can_focus = false;
            item.setSensitive(false);
        }
        for (const text of this._history) {
            const oneLine = text.replace(/\s+/g, ' ').trim();
            const label = oneLine.length > LABEL_CHARS
                ? `${oneLine.slice(0, LABEL_CHARS)}…` : oneLine;
            const item = this._popup.addAction(label || '(blank)', () => {
                // set_text() makes the shell the clipboard owner before it
                // returns, so the paste request that follows reads this text.
                St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD, text);
                this._paste();
            });
            item.can_focus = false;
        }
        if (this._history.length > 0) {
            this._popup.addMenuItem(new PopupMenu.PopupSeparatorMenuItem());
            const clear = this._popup.addAction('Clear history and clipboard', () => {
                this._history = [];
                // Replace the current clipboard content too; the owner change
                // this causes records nothing because the text is empty.
                St.Clipboard.get_default().set_text(St.ClipboardType.CLIPBOARD, '');
            });
            clear.can_focus = false;
        }
        Main.layoutManager.addTopChrome(this._popup.actor);
        this._popup.open(true);
    }
}
