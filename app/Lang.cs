using System;
using System.Globalization;
using System.Windows.Markup;

namespace LhpKonwerter
{
    /// <summary>Język programu: polski przy polskim Windowsie, w pozostałych angielski. Przełącznik jest w oknie.</summary>
    public static class Lang
    {
        public static bool IsPolish = (Environment.GetEnvironmentVariable("LHP_LANG") ?? CultureInfo.CurrentUICulture.TwoLetterISOLanguageName) == "pl";
        public static CultureInfo Culture => CultureInfo.GetCultureInfo(IsPolish ? "pl-PL" : "en-US");
        public static string T(string polish, string english) => IsPolish ? polish : english;
    }

    /// <summary>Tekst w XAML: {local:T 'po polsku', 'in English'}.</summary>
    [MarkupExtensionReturnType(typeof(string))]
    public sealed class TExtension : MarkupExtension
    {
        readonly string polish, english;

        public TExtension(string polish, string english)
        {
            this.polish = polish;
            this.english = english;
        }

        public override object ProvideValue(IServiceProvider services) => Lang.T(polish, english);
    }
}
