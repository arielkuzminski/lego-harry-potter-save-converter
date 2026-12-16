using System;
using System.Runtime.InteropServices;
using System.Windows;
using System.Windows.Interop;

namespace LhpKonwerter
{
    /// <summary>Zwykłe okno Windows w trybie wyboru folderu. WPF w .NET Framework go nie ma.</summary>
    static class FolderPicker
    {
        const uint PickFolders = 0x20, ForceFileSystem = 0x40, FileSystemPath = 0x80058000;

        public static string Pick(Window owner, string title)
        {
            var dialog = (IFileOpenDialog)new FileOpenDialogClass();
            try
            {
                dialog.GetOptions(out var options);
                dialog.SetOptions(options | PickFolders | ForceFileSystem);
                dialog.SetTitle(title);
                if (dialog.Show(new WindowInteropHelper(owner).Handle) != 0) return null;
                dialog.GetResult(out var item);
                item.GetDisplayName(FileSystemPath, out var path);
                return path;
            }
            finally { Marshal.ReleaseComObject(dialog); }
        }

        [ComImport, Guid("DC1C5A9C-E88A-4DDE-A5A1-60F82A20AEF7")]
        class FileOpenDialogClass { }

        // Kolejność metod musi odpowiadać interfejsowi COM.
        [ComImport, Guid("42F85136-DB7E-439C-85F1-E4075D135FC8"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IFileOpenDialog
        {
            [PreserveSig] int Show(IntPtr owner);
            void SetFileTypes(uint count, IntPtr types);
            void SetFileTypeIndex(uint index);
            void GetFileTypeIndex(out uint index);
            void Advise(IntPtr events, out uint cookie);
            void Unadvise(uint cookie);
            void SetOptions(uint options);
            void GetOptions(out uint options);
            void SetDefaultFolder(IShellItem item);
            void SetFolder(IShellItem item);
            void GetFolder(out IShellItem item);
            void GetCurrentSelection(out IShellItem item);
            void SetFileName([MarshalAs(UnmanagedType.LPWStr)] string name);
            void GetFileName([MarshalAs(UnmanagedType.LPWStr)] out string name);
            void SetTitle([MarshalAs(UnmanagedType.LPWStr)] string title);
            void SetOkButtonLabel([MarshalAs(UnmanagedType.LPWStr)] string text);
            void SetFileNameLabel([MarshalAs(UnmanagedType.LPWStr)] string label);
            void GetResult(out IShellItem item);
        }

        [ComImport, Guid("43826D1E-E718-42EE-BC55-A1E261C37BFE"), InterfaceType(ComInterfaceType.InterfaceIsIUnknown)]
        interface IShellItem
        {
            void BindToHandler(IntPtr context, ref Guid handler, ref Guid id, out IntPtr result);
            void GetParent(out IShellItem parent);
            void GetDisplayName(uint form, [MarshalAs(UnmanagedType.LPWStr)] out string name);
        }
    }
}
