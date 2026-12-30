using Microsoft.UI.Xaml;
using Microsoft.UI.Xaml.Controls;
using Microsoft.UI.Xaml.Input;
using System.Diagnostics;
using Windows.System;
namespace JarvisAI;
public sealed partial class MainWindow : Window
{
    private readonly HybridAssistantService _assistant = new();
    public MainWindow()
    {
        InitializeComponent();
        Title = "Jarvis AI Desktop";
    }
    private async void Send_Click(object sender, RoutedEventArgs e) => await SendPromptAsync();
    private async void PromptBox_KeyDown(object sender, KeyRoutedEventArgs e)
    {
        if (e.Key == VirtualKey.Enter && !Microsoft.UI.Input.InputKeyboardSource.GetKeyStateForCurrentThread(VirtualKey.Shift).HasFlag(Windows.UI.Core.CoreVirtualKeyStates.Down))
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
        ConnectionStatus.Text = "● جاري التفكير...";
        ConnectionStatus.Foreground = Microsoft.UI.Colors.Gold;
        try { AddMessage(await _assistant.AskAsync(prompt), false); }
        catch (Exception ex) { AddMessage($"حصل خطأ: {ex.Message}", false); }
        finally
        {
            ConnectionStatus.Text = "● جاهز";
            ConnectionStatus.Foreground = Microsoft.UI.Colors.LightGreen;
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
            Child = new TextBlock
            {
                Text = text,
                TextWrapping = Microsoft.UI.Xaml.TextWrapping.Wrap,
                Foreground = new Microsoft.UI.Xaml.Media.SolidColorBrush(Microsoft.UI.Colors.White),
                FontSize = 15
            }
        };
        MessagesPanel.Children.Add(bubble);
        ChatScroll.ChangeView(null, ChatScroll.ExtentHeight, null);
    }
    private void NewChat_Click(object sender, RoutedEventArgs e)
    {
        MessagesPanel.Children.Clear();
        AddMessage("محادثة جديدة. أقدر أساعدك في تشغيل تطبيقات Windows أو الإجابة عن أسئلتك.", false);
    }
    private void Voice_Click(object sender, RoutedEventArgs e) =>
        AddMessage("ميزة الصوت قيد التجهيز. هنضيف التعرف على الكلام العربي وتشغيل الميكروفون بعد تحديد محرك STT المناسب لجهازك.", false);
    private void Memory_Click(object sender, RoutedEventArgs e) =>
        AddMessage("قسم الذاكرة المحلية SQLite ضمن المرحلة التالية. لن يتم حفظ بياناتك قبل تفعيل الإعدادات المناسبة.", false);
    private void Settings_Click(object sender, RoutedEventArgs e) =>
        AddMessage("الإعدادات: الاتصال السحابي يستخدم متغير البيئة JARVIS_API_KEY. لا تضع مفتاح API داخل ملفات المشروع أو GitHub.", false);
}
