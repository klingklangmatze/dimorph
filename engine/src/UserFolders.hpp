// Where own kits and sounds belong: the User Library that Live names in its preferences, else its usual
// place, else a folder of our own. SPDX-License-Identifier: GPL-3.0-only
#pragma once
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <string>
#include <vector>
#ifndef _WIN32
#include <pwd.h>
#include <unistd.h>
#endif

namespace dimorph
{
namespace fs = std::filesystem;

inline std::string plainText(std::string s) // the five XML entities
{
    const char* const pairs[][2] = { { "&lt;", "<" }, { "&gt;", ">" }, { "&quot;", "\"" }, { "&apos;", "'" }, { "&#39;", "'" }, { "&amp;", "&" } };
    for (auto& p : pairs)
        for (size_t at = 0; (at = s.find(p[0], at)) != std::string::npos; at += 1) s.replace(at, std::string(p[0]).size(), p[1]);
    return s;
}
inline std::string valueOf(const std::string& text, const std::string& tag) // <tag Value="...">
{
    const std::string head = "<" + tag + " Value=\"";
    size_t a = text.find(head);
    if (a == std::string::npos) return "";
    a += head.size();
    const size_t b = text.find('"', a);
    return b == std::string::npos ? "" : plainText(text.substr(a, b - a));
}
// prefs holds one folder for each version of Live; the file changed last counts
inline fs::path userLibrary(const fs::path& prefs)
{
    std::error_code e;
    fs::path best;
    fs::file_time_type bestTime{};
    for (fs::directory_iterator it(prefs, e), end; !e && it != end; it.increment(e))
        for (const char* sub : { "Library.cfg", "Preferences/Library.cfg" })
        {
            const fs::path file = it->path() / sub;
            std::error_code f;
            const auto time = fs::last_write_time(file, f);
            if (f || (!best.empty() && time <= bestTime)) continue;
            std::ifstream in(file, std::ios::binary);
            const std::string all((std::istreambuf_iterator<char>(in)), std::istreambuf_iterator<char>());
            const size_t a = all.find("<UserLibrary>"), b = all.find("</UserLibrary>");
            if (a == std::string::npos || b == std::string::npos || b < a) continue;
            const std::string part = all.substr(a, b - a), name = valueOf(part, "ProjectName"), path = valueOf(part, "ProjectPath");
            if (name.empty() || path.empty()) continue;
            const fs::path found = fs::u8path(path) / fs::u8path(name);
            if (fs::is_directory(found, f)) { best = found; bestTime = time; }
        }
    return best;
}
// best place first, only folders that exist; the last one is made if there is no other
inline std::vector<std::string> userFolders(const fs::path& prefs, const fs::path& usual, const fs::path& own)
{
    std::vector<std::string> out;
    std::error_code e;
    const fs::path lib = userLibrary(prefs);
    if (!lib.empty()) out.push_back(lib.generic_u8string());
    if (fs::is_directory(usual, e) && usual != lib) out.push_back(usual.generic_u8string());
    if (out.empty()) fs::create_directories(own, e);
    if (fs::is_directory(own, e)) out.push_back(own.generic_u8string());
    return out;
}
inline std::vector<std::string> userFolders()
{
#ifdef _WIN32
    const wchar_t *home = _wgetenv(L"USERPROFILE"), *data = _wgetenv(L"APPDATA");
    if (!home || !data) return {};
    return userFolders(fs::path(data) / "Ableton", fs::path(home) / "Documents/Ableton/User Library", fs::path(data) / "Dimorph");
#else
    const char* home = getenv("HOME");
    if (!home || !*home) { const passwd* p = getpwuid(getuid()); home = p ? p->pw_dir : nullptr; }
    if (!home || !*home) return {};
    const fs::path h = home;
    return userFolders(h / "Library/Preferences/Ableton", h / "Music/Ableton/User Library", h / "Library/Application Support/Dimorph");
#endif
}
} // namespace dimorph
