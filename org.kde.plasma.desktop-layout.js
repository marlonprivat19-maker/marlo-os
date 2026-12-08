// MARLO OS desktop layout: one bottom panel with centered-feel Windows 11 structure.
var panel = new Panel;
panel.location = "bottom";
panel.height = 46;
panel.hiding = "none";

panel.addWidget("org.kde.plasma.panelspacer");   // left spacer: centers start + tasks
panel.addWidget("org.marlo.startmenu");

var tasks = panel.addWidget("org.kde.plasma.icontasks");
tasks.currentConfigGroup = ["General"];
tasks.writeConfig("launchers", [
    "applications:org.kde.dolphin.desktop",
    "applications:firefox-esr.desktop",
    "applications:org.kde.konsole.desktop",
    "applications:marlo-settings.desktop",
    "applications:org.kde.discover.desktop"
]);

panel.addWidget("org.kde.plasma.panelspacer");   // right spacer
panel.addWidget("org.kde.plasma.marginsseparator");
panel.addWidget("org.kde.plasma.systemtray");   // network, volume, battery, notifications by default
panel.addWidget("org.kde.plasma.digitalclock"); // click opens the calendar
panel.addWidget("org.kde.plasma.showdesktop");
