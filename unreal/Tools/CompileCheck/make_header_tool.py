"""Builds a small program round Unreal's own header tool, so that the game's code can be type-checked on a machine without Unreal.
Needs a working copy of Epic's source (ENGINE) and .NET 10. Nothing of Epic's is kept in this repository: it is read from that copy each time.
   python3 make_header_tool.py [ENGINE] [WORK]          then: python3 check.py PROJECT_DIR --gen"""
import re, os, sys, subprocess
E = sys.argv[1] if len(sys.argv) > 1 else '/home/claude/unrealengine/unrealengine/Engine'; W = sys.argv[2] if len(sys.argv) > 2 else '/home/claude/work/uht'
os.makedirs(W, exist_ok=True); os.chdir(W); P = E+'/Source/Programs'
t = open(P+'/UnrealBuildTool/Modes/UnrealHeaderToolMode.cs', encoding='utf-8-sig').read(); a = t.index('public class UhtConfigImpl'); b = t.index('class UhtGlobalOptions'); b = t.rfind('}', 0, b)+1; body = t[a:b]
body = body.replace('DirectoryReference ConfigDirectory = DirectoryReference.Combine(Unreal.EngineDirectory, "Programs", "UnrealHeaderTool");', '')
body = re.sub(r'_ini = ConfigCache\.ReadHierarchy\([^;]*;', '_ini = ConfigHierarchy.Load();', body); body = re.sub(r'ConfigHierarchy editorConfig = [^;]*;', 'ConfigHierarchy editorConfig = _ini;', body)
open('Driver.cs', 'w').write('''using System; using System.Collections.Generic; using System.IO; using System.Linq; using System.Text;
using EpicGames.Core; using EpicGames.UHT.Tables; using EpicGames.UHT.Tokenizer; using EpicGames.UHT.Types; using EpicGames.UHT.Utils;
using Microsoft.Extensions.Logging;
namespace UnrealBuildBase { }
namespace Drv {
public class ConfigHierarchy {
  Dictionary<string,Dictionary<string,List<string>>> S=new(StringComparer.OrdinalIgnoreCase);
  public static ConfigHierarchy Load(){ var h=new ConfigHierarchy(); string e=Environment.GetEnvironmentVariable("UE_ENGINE")!;
    foreach(var f in new[]{e+"/Config/BaseEngine.ini",e+"/Programs/UnrealHeaderTool/Config/DefaultEngine.ini"}){ string sec="";
      foreach(var l0 in File.ReadAllLines(f)){ var l=l0.Trim(); if(l.Length==0||l[0]==';')continue; if(l[0]=='['){sec=l.Trim('[',']');continue;}
        int i=l.IndexOf('='); if(i<0)continue; var k=l.Substring(0,i).TrimStart('+','.','-','!').Trim(); var v=l.Substring(i+1).Trim().Trim('"');
        if(l[0]=='-'||l[0]=='!')continue; if(!h.S.TryGetValue(sec,out var d))h.S[sec]=d=new(StringComparer.OrdinalIgnoreCase); if(!d.TryGetValue(k,out var L))d[k]=L=new(); if(!L.Contains(v)) L.Add(v);} }
    return h; }
  public bool TryGetValues(string s,string k,[System.Diagnostics.CodeAnalysis.NotNullWhen(true)] out IReadOnlyList<string>? v){ v=null; if(S.TryGetValue(s,out var d)&&d.TryGetValue(k,out var l)){v=l;return true;} return false; }
  public bool TryGetValue(string s,string k,[System.Diagnostics.CodeAnalysis.NotNullWhen(true)] out string? v){ v=null; if(TryGetValues(s,k,out var l)){v=l[^1];return true;} return false; }
  public bool TryGetValue(string s,string k,out bool v){ v=false; return TryGetValue(s,k,out string? x)&&TryParse(x,out v); }
  public bool GetBool(string s,string k,out bool v)=>TryGetValue(s,k,out v);
  public static bool TryParse(string x,out bool v){ v=x.Equals("true",StringComparison.OrdinalIgnoreCase)||x=="1"; return true; }
  public static bool TryParse(string x,[System.Diagnostics.CodeAnalysis.NotNullWhen(true)] out Dictionary<string,string>? p){ p=new(StringComparer.OrdinalIgnoreCase); foreach(var a in x.Trim('(',')').Split(',')){int i=a.IndexOf('=');if(i>0)p[a.Substring(0,i).Trim()]=a.Substring(i+1).Trim().Trim('"');} return true; }
}
'''+body+'''
static class Program { static int Main(string[] a){ using var lf=LoggerFactory.Create(b=>b.AddSimpleConsole(o=>o.SingleLine=true)); var log=lf.CreateLogger("UHT"); var args=new CommandLineArguments(a.Skip(2).ToArray());
  var T=new UhtTables(); var C=new UhtConfigImpl(args); var s=new UhtSession(log){Tables=T,Config=C,FileManager=new UhtStdFileManager(),EngineDirectory=Environment.GetEnvironmentVariable("UE_ENGINE"),ProjectFile=a[0],ProjectDirectory=Path.GetDirectoryName(a[0]),ReferenceDirectory="/tmp/ref",VerifyDirectory="/tmp/ver",GoWide=true};
  s.Run(a[1],args); s.LogMessages(); Console.WriteLine($"files written {s.FilesWritten.Count} errors {s.HasErrors}"); return s.HasErrors?1:0; } }
}
''')
B = 'where T : unmanaged => h.AppendData(System.Runtime.InteropServices.MemoryMarshal.AsBytes(b)); '
open('Stubs.cs', 'w').write('''using System; using System.Security.Cryptography;
namespace JetBrains.Annotations { [AttributeUsage(AttributeTargets.All, AllowMultiple = true)] public class StringFormatMethodAttribute : Attribute { public StringFormatMethodAttribute(string s) { } } }
// Stand-in for the Blake3 package: any stable 256-bit digest will do, because it only fingerprints generated files.
namespace Blake3 {
  public struct Hash { byte[] d; public Hash(byte[] b) { d = b; } public Span<byte> AsSpan() => d; public ReadOnlySpan<byte> AsSpanUnsafe() => d; public void CopyTo(Span<byte> o) => d.AsSpan().CopyTo(o); }
  public struct Hasher : IDisposable { IncrementalHash h; public static Hasher New() => new Hasher { h = IncrementalHash.CreateHash(HashAlgorithmName.SHA256) }; public void Update(ReadOnlySpan<byte> b) => h.AppendData(b);
    public void UpdateWithJoin<T>(ReadOnlySpan<T> b) '''+B+'public void Update<T>(ReadOnlySpan<T> b) '+B+'public void Update<T>(Span<T> b) '+B+'''public Hash Finalize() => new Hash(h.GetCurrentHash()); public void Finalize(Span<byte> o) => h.GetCurrentHash().AsSpan(0, Math.Min(32, o.Length)).CopyTo(o);
    public static Hash Hash(ReadOnlySpan<byte> b) => new Hash(SHA256.HashData(b)); public static void Hash(ReadOnlySpan<byte> b, Span<byte> o) => SHA256.HashData(b).AsSpan(0, Math.Min(32, o.Length)).CopyTo(o); public void Dispose() => h?.Dispose(); }
}
''')
X = P+'/Shared/EpicGames.Build/'; F = ['System/DirectoryEnumerator', 'System/AssemblyExtensions', 'System/FileItem', 'System/Parallel2', 'System/DirectoryItem', 'System/AppDomainExtensions', 'Unreal', 'Exceptions/BuildException', 'Exceptions/BuildExceptionExtensions', 'Exceptions/BuildLogEventException', 'Exceptions/CompilationResultException', 'Automation/ExitCode', 'System/DirectoryLookupCache']
inc = ''.join('<Compile Include="%s"/>' % f for f in ['Driver.cs', 'Stubs.cs']+[X+f+'.cs' for f in F]+[P+'/Shared/EpicGames.IoHash/*.cs', P+'/Shared/EpicGames.UHT/**/*.cs'])
open('uht.csproj', 'w').write('<Project Sdk="Microsoft.NET.Sdk"><PropertyGroup><OutputType>Exe</OutputType><TargetFramework>net10.0</TargetFramework><Nullable>enable</Nullable><AllowUnsafeBlocks>true</AllowUnsafeBlocks><NoWarn>$(NoWarn);CS1591;CS1573;CA1416;CS8632;SYSLIB0051;CS0618;NU1701</NoWarn><EnableDefaultCompileItems>false</EnableDefaultCompileItems><GenerateAssemblyInfo>false</GenerateAssemblyInfo><TreatWarningsAsErrors>false</TreatWarningsAsErrors></PropertyGroup><ItemGroup><FrameworkReference Include="Microsoft.AspNetCore.App"/>'+inc+f'<Compile Include="{P}/Shared/EpicGames.Core/**/*.cs" Exclude="{P}/Shared/EpicGames.Core/obj/**;{P}/Shared/EpicGames.Core/Telemetry/**;{P}/Shared/EpicGames.Core/CommandHost.cs"/></ItemGroup></Project>')
open('nuget.config', 'w').write('<configuration><packageSources><clear/></packageSources></configuration>')
r = subprocess.run(['dotnet', 'build', '-c', 'Debug', '--nologo', '-v', 'q'], capture_output=True, text=True); print('\n'.join(sorted({re.sub(r'\[.*', '', l).split('/Shared/')[-1] for l in (r.stdout+r.stderr).splitlines() if 'error' in l})[:25]) or 'header tool ready')
