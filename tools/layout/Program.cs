// One process per application so each loads its actual resources and theme.
using System.Text.Json;
using Avalonia;
using Avalonia.Controls;
using Avalonia.Headless;
using Avalonia.Styling;
using Avalonia.Threading;
using Avalonia.VisualTree;

Environment.SetEnvironmentVariable("GX80_AUTOSTART", null);
Environment.SetEnvironmentVariable("GX80_AUTOPILOT", null);
Environment.SetEnvironmentVariable("GX80_DEV", "1");

if (args is ["installer"])
{
    Setup<Gx80Installer.App>();
    var window = new Gx80Installer.MainWindow();
    var vm = (Gx80Installer.ViewModels.MainViewModel)window.DataContext!;
    Check(window, "welcome", "Install SYSTEM 85", "Remove SYSTEM 85", "Try it with a simulated camera");
    vm.OnPrompt(new("prompt", JsonSerializer.SerializeToElement(new { kind = "file", url = "https://example.org" })));
    Check(window, "file", "Choose the file…", "Open Panasonic's page", "I don't have it");
    vm.OnPrompt(new("prompt", JsonSerializer.SerializeToElement(new { kind = "update", text = "Wait for the camera to restart." })));
    Check(window, "recovery", "The camera restarted by itself", "Something else happened");
}
else if (args is ["webcam"])
{
    Setup<NovaWebcam.App>();
    var vm = new NovaWebcam.ViewModels.MainViewModel(startEngine: false);
    var window = new NovaWebcam.MainWindow(vm);
    vm.OnMessage(new("env", JsonSerializer.SerializeToElement(new { ready = "Ready for a test picture without a camera." })));
    Check(window, "ready", "Start", "Set up", "Test picture (no camera)", "Camera HUD (experimental)");
    vm.OnMessage(new("error", JsonSerializer.SerializeToElement(new {
        title = "Camera unavailable",
        text = "Check the USB cable and make sure the camera is in recording mode before starting the webcam again."
    })));
    Check(window, "error", "Start", "Dismiss", "Set up");
}
else throw new ArgumentException("Choose installer or webcam.");

static void Setup<T>() where T : Application, new() =>
    AppBuilder.Configure<T>().WithInterFont().UseSkia()
        .UseHeadless(new AvaloniaHeadlessPlatformOptions { UseHeadlessDrawing = false })
        .SetupWithoutStarting();

static void Check(Window window, string screen, params string[] labels)
{
    var original = new Size(window.Width, window.Height);
    if (!window.IsVisible) window.Show();
    foreach (var theme in new[] { ThemeVariant.Light, ThemeVariant.Dark })
    foreach (var size in new[] { new Size(window.MinWidth, window.MinHeight), original })
    {
        window.RequestedThemeVariant = theme;
        window.Width = size.Width;
        window.Height = size.Height;
        Dispatcher.UIThread.RunJobs();
        window.UpdateLayout();
        var context = $"{window.Title} {screen} {theme} at {size}";
        if (window.ActualThemeVariant != theme) throw new Exception($"{context} got {window.ActualThemeVariant}");
        if (window.ClientSize != size) throw new Exception($"{context} got {window.ClientSize}");
        var visible = window.GetVisualDescendants().Where(v => v.IsEffectivelyVisible).ToList();
        var actions = visible.OfType<Button>().Where(b => labels.Contains(b.Content as string)).ToList();
        foreach (var label in labels)
        {
            var button = actions.SingleOrDefault(b => Equals(b.Content, label))
                ?? throw new Exception($"{context} missing action {label}");
            // A vertically scrolling form is fine if each action can be brought into view.
            button.BringIntoView();
            Dispatcher.UIThread.RunJobs();
            window.UpdateLayout();
            CheckBounds(window, button, context, label);
        }
        foreach (var text in visible.OfType<TextBlock>().Where(t => !string.IsNullOrWhiteSpace(t.Text)))
        {
            if (text.TextLayout.TextLines.Any(line => line.HasCollapsed || line.HasOverflowed))
                throw new Exception($"{context} truncated text {text.Text}");
        }
        Console.WriteLine($"{context} passed ({actions.Count} actions)");
    }
}

static void CheckBounds(Window window, Button button, string context, string label)
{
    if (button.Bounds.Width <= 0 || button.Bounds.Height <= 0)
        throw new Exception($"{context} empty action {label}");
    foreach (var parent in button.GetVisualAncestors().Where(v => v.ClipToBounds || v == window))
    {
        var p = button.TranslatePoint(default, parent) ?? throw new Exception("Detached action");
        if (p.X < -1 || p.Y < -1 || p.X + button.Bounds.Width > parent.Bounds.Width + 1 ||
            p.Y + button.Bounds.Height > parent.Bounds.Height + 1)
            throw new Exception($"{context} clipped action {label} at {p} in {parent.GetType().Name} {parent.Bounds}");
    }
}
