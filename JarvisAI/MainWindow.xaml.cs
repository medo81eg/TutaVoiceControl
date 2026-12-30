using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using Windows.System;

namespace OmarAI;

public sealed partial class MainWindow : Window
{
    private readonly HybridAssistantService _assistant = new();

    public MainWindow()
    {
        InitializeComponent();
        Title = "Omar AI Desktop";
    }

    private async void Send_Click(object sender, RoutedEventArgs e) => await SendPromptAsync();

    private async void PromptBox_KeyDown(object sender, KeyRoutedEventArgs e)
    {
        if (e.Key == VirtualKey.Enter)
        {
            e.Handled = true;
            await SendPromptAsync();
        }
    }

    private async Task SendPromptAsync()
    {
        var prompt = PromptBox.Text.Trim();
        if (string.IsNullOrWhiteSpace(prompt)) return;
        AddMessage(prompt, true);
        PromptBox.Text = string.Empty;
        ConnectionStatus.Text = "● عمر بيفكر...";
        ConnectionStatus.Foreground = new Microsoft.UI.Xaml.Media.SolidColorBrush(Microsoft.UI.Colors.Gold);
        try { AddMessage(await _assistant.AskAsync(prompt), false); }
        catch (TaskCanceledException) { AddMessage("الاتصال أخد وقت أطول من المتوقع. راجع الإنترنت وحاول تاني.", false); }
        catch (Exception ex) { AddMessage($"حصل خطأ: {ex.Message}", false); }
        finally
        {
            ConnectionStatus.Text = "● جاهز";
            ConnectionStatus.Foreground = new Microsoft.UI.Xaml.Media.SolidColorBrush(Microsoft.UI.Colors.LightGreen);
        }
    }

    private void AddMessage(string text, bool isUser)
    {
        var bubble = new Border
        {
            Background = new Microsoft.UI.Xaml.Media.SolidColorBrush(isUser
                ? Microsoft.UI.ColorHelper.FromArgb(255, 39, 69, 111)
                : Microsoft.UI.ColorHelper.FromArgb(255, 23, 36, 58)),
            CornerRadius = new Microsoft.UI.Xaml.CornerRadius(14),
            Padding = new Thickness(16),
            MaxWidth = 760,
            HorizontalAlignment = isUser ? HorizontalAlignment.Right : HorizontalAlignment.Left,
            Child = new TextBlock { Text = text, TextWrapping = Microsoft.UI.Xaml.TextWrapping.Wrap,
                Foreground = new Microsoft.UI.Xaml.Media.SolidColorBrush(Microsoft.UI.Colors.White), FontSize = 15 }
        };
        MessagesPanel.Children.Add(bubble);
        ChatScroll.ChangeView(null, ChatScroll.ExtentHeight, null);
    }

    private void NewChat_Click(object sender, RoutedEventArgs e)
    {
        MessagesPanel.Children.Clear();
        AddMessage("أهلًا، أنا عمر. اكتب طلبك وهنبدأ محادثة جديدة.", false);
    }

    private void Voice_Click(object sender, RoutedEventArgs e) =>
        AddMessage("التعرف الصوتي العربي لسه مش مفعّل في النسخة دي. هنضيف محرك صوت خفيف أو سحابي بعد اختبار توافقه مع جهازك.", false);

    private void Memory_Click(object sender, RoutedEventArgs e) =>
        AddMessage("الذاكرة الدائمة باستخدام SQLite لسه ضمن التطوير. المحادثات الحالية مش بتتحفظ بعد إغلاق التطبيق.", false);

    private void Settings_Click(object sender, RoutedEventArgs e) =>
        AddMessage("إعداد الاتصال: استخدم متغيرات البيئة OMAR_API_KEY وOMAR_API_BASE_URL وOMAR_MODEL. متحطش مفتاح API داخل ملفات المشروع أو GitHub.", false);
}
