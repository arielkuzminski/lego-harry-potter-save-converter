using System.Windows;

namespace LhpKonwerter
{
    public partial class App : Application
    {
        protected override async void OnStartup(StartupEventArgs e)
        {
            base.OnStartup(e);
            DispatcherUnhandledException += (s, args) =>
            {
                args.Handled = true;
                MessageBox.Show(Lang.T("Wystąpił nieoczekiwany błąd:\n", "Unexpected error:\n") + args.Exception.Message, "LEGO Harry Potter Save Converter", MessageBoxButton.OK, MessageBoxImage.Error);
            };
            var window = new MainWindow();
            window.Show();
            // Plik albo folder upuszczony na ikonę programu trafia do argumentów.
            if (e.Args.Length > 0) await window.OpenPaths(e.Args);
            else await window.FindSaves();
        }
    }
}
