using System.Diagnostics;
using System.Net.Http.Headers;
using System.Text;
using System.Text.Json;

namespace OmarAI;

/// <summary>Lightweight local-first actions with optional cloud AI for low-memory PCs.</summary>
public sealed class HybridAssistantService
{
    private static readonly HttpClient Http = new() { Timeout = TimeSpan.FromSeconds(45) };
    private readonly string? _apiKey = Environment.GetEnvironmentVariable("OMAR_API_KEY");
    private readonly string _endpoint = Environment.GetEnvironmentVariable("OMAR_API_BASE_URL") ?? "https://api.openai.com/v1/chat/completions";
    private readonly string _model = Environment.GetEnvironmentVariable("OMAR_MODEL") ?? "gpt-4o-mini";

    public async Task<string> AskAsync(string prompt, CancellationToken cancellationToken = default)
    {
        var localResult = TryRunLocalCommand(prompt);
        if (localResult is not null) return localResult;
        if (string.IsNullOrWhiteSpace(_apiKey))
            return "أنا عمر. الاتصال السحابي لسه مش متظبط. أضف OMAR_API_KEY كمتغير بيئة في Windows، واختياريًا OMAR_API_BASE_URL وOMAR_MODEL. أوامر فتح البرامج المحلية تشتغل من غير مفتاح.";

        var payload = new
        {
            model = _model,
            messages = new[]
            {
                new { role = "system", content = "اسمك عمر (OMAR)، مساعد شخصي يعمل على Windows. تحدث بالعربية المصرية بوضوح. الجهاز محدود الموارد (6GB RAM وNVIDIA GeForce 820M)، فلا تفترض وجود نموذج محلي ثقيل. لا تدّع تنفيذ إجراء على الكمبيوتر إلا إذا تم فعلًا. اطلب تأكيد المستخدم قبل الحذف أو إرسال بيانات أو أي إجراء حساس." },
                new { role = "user", content = prompt }
            },
            temperature = 0.4
        };

        using var request = new HttpRequestMessage(HttpMethod.Post, _endpoint);
        request.Headers.Authorization = new AuthenticationHeaderValue("Bearer", _apiKey);
        request.Content = new StringContent(JsonSerializer.Serialize(payload), Encoding.UTF8, "application/json");
        using var response = await Http.SendAsync(request, cancellationToken);
        if (!response.IsSuccessStatusCode)
            return $"تعذر الاتصال بمزود الذكاء الاصطناعي ({(int)response.StatusCode}). راجع عنوان الخدمة ومفتاح الاتصال.";

        var body = await response.Content.ReadAsStringAsync(cancellationToken);
        using var document = JsonDocument.Parse(body);
        if (!document.RootElement.TryGetProperty("choices", out var choices) || choices.GetArrayLength() == 0 ||
            !choices[0].TryGetProperty("message", out var message) || !message.TryGetProperty("content", out var content))
            return "وصل رد غير متوقع من مزود الذكاء الاصطناعي.";
        return content.GetString() ?? "مزود الذكاء الاصطناعي مرجعش رد نصي.";
    }

    private static string? TryRunLocalCommand(string prompt)
    {
        var command = prompt.Trim().ToLowerInvariant();
        string? target = command switch
        {
            "افتح المفكرة" or "افتح notepad" or "open notepad" => "notepad.exe",
            "افتح الحاسبة" or "افتح calculator" or "open calculator" => "calc.exe",
            "افتح الرسام" or "افتح paint" or "open paint" => "mspaint.exe",
            "افتح مستكشف الملفات" or "افتح الملفات" or "open file explorer" => "explorer.exe",
            _ => null
        };
        if (target is null) return null;
        try
        {
            Process.Start(new ProcessStartInfo(target) { UseShellExecute = true });
            return $"تمام، بعت أمر فتح {target} لنظام Windows.";
        }
        catch (Exception ex) { return $"مقدرتش أفتح التطبيق: {ex.Message}"; }
    }
}
