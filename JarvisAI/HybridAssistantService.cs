using System.Diagnostics;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;
namespace JarvisAI;
/// <summary>Local Windows actions first, optional OpenAI-compatible cloud endpoint second.</summary>
public sealed class HybridAssistantService
{
    private static readonly HttpClient Http = new();
    private readonly string? _apiKey = Environment.GetEnvironmentVariable("JARVIS_API_KEY");
    private readonly string _endpoint = Environment.GetEnvironmentVariable("JARVIS_API_BASE_URL") ?? "https://api.openai.com/v1/chat/completions";
    private readonly string _model = Environment.GetEnvironmentVariable("JARVIS_MODEL") ?? "gpt-4o-mini";
    public async Task<string> AskAsync(string prompt, CancellationToken cancellationToken = default)
    {
        var localResult = TryRunLocalCommand(prompt);
        if (localResult is not null) return localResult;
        if (string.IsNullOrWhiteSpace(_apiKey))
            return "الاتصال السحابي غير مهيأ بعد. اضبط JARVIS_API_KEY وJARVIS_API_BASE_URL وJARVIS_MODEL في متغيرات بيئة Windows. الأوامر المحلية الأساسية تعمل بدون مفتاح.";
        var payload = new
        {
            model = _model,
            messages = new[]
            {
                new { role = "system", content = "أنت Jarvis، مساعد Windows شخصي. أجب بالعربية المصرية بوضوح. لا تدّع تنفيذ أي إجراء على الكمبيوتر إلا إذا تم تنفيذه فعلًا." },
                new { role = "user", content = prompt }
            },
            temperature = 0.4
        };
        using var request = new HttpRequestMessage(HttpMethod.Post, _endpoint);
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _apiKey);
        request.Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json");
        using var response = await Http.SendAsync(request, cancellationToken);
        if (!response.IsSuccessStatusCode)
            return $"تعذر الاتصال بمزود الذكاء الاصطناعي ({(int)response.StatusCode}). راجع عنوان الخدمة والمفتاح.";
        var body = await response.Content.ReadAsStringAsync(cancellationToken);
        using var document = JsonDocument.Parse(body);
        return document.RootElement.GetProperty("choices")[0].GetProperty("message").GetProperty("content").GetString()
            ?? "لم يصل رد نصي من مزود الذكاء الاصطناعي.";
    }
    private static string? TryRunLocalCommand(string prompt)
    {
        var command = prompt.Trim().ToLowerInvariant();
        string? target = command switch
        {
            "افتح المفكرة" or "افتح notepad" or "open notepad" => "notepad.exe",
            "افتح الحاسبة" or "افتح calculator" or "open calculator" => "calc.exe",
            "افتح الرسام" or "افتح paint" or "open paint" => "mspaint.exe",
            "افتح مستكشف الملفات" or "open file explorer" => "explorer.exe",
            _ => null
        };
        if (target is null) return null;
        try
        {
            Process.Start(new ProcessStartInfo(target) { UseShellExecute = true });
            return $"تم إرسال أمر فتح {target} إلى Windows.";
        }
        catch (Exception ex) { return $"لم أتمكن من فتح التطبيق: {ex.Message}"; }
    }
}
