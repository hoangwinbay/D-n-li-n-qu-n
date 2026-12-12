#include "resolver.hpp"

#include <dlfcn.h>
#include <fstream>
#include <iomanip>
#include <sstream>
#include <vector>

namespace vortex::il2cpp {

uintptr_t Resolver::base_addr_ = 0;
bool Resolver::initialized_ = false;

namespace {

using FnDomainGet = Il2CppDomain* (*)();
using FnDomainGetAssemblies = const Il2CppAssembly** (*)(const Il2CppDomain*, size_t*);
using FnAssemblyGetImage = const Il2CppImage* (*)(const Il2CppAssembly*);
using FnClassFromName = Il2CppClass* (*)(const Il2CppImage*, const char*, const char*);
using FnClassGetMethodFromName = const MethodInfo* (*)(Il2CppClass*, const char*, int);
using FnImageGetClassCount = size_t (*)(const Il2CppImage*);
using FnImageGetClass = Il2CppClass* (*)(const Il2CppImage*, size_t);
using FnClassGetName = const char* (*)(Il2CppClass*);
using FnClassGetNamespace = const char* (*)(Il2CppClass*);
using FnClassGetMethods = const MethodInfo* (*)(Il2CppClass*, void**);
using FnMethodGetName = const char* (*)(const MethodInfo*);
using FnClassGetFields = void* (*)(Il2CppClass*, void**);
using FnFieldGetName = const char* (*)(void*);
using FnFieldGetOffset = size_t (*)(void*);

FnDomainGet g_domain_get = nullptr;
FnDomainGetAssemblies g_domain_get_assemblies = nullptr;
FnAssemblyGetImage g_assembly_get_image = nullptr;
FnClassFromName g_class_from_name = nullptr;
FnClassGetMethodFromName g_class_get_method = nullptr;
FnImageGetClassCount g_image_get_class_count = nullptr;
FnImageGetClass g_image_get_class = nullptr;
FnClassGetName g_class_get_name = nullptr;
FnClassGetNamespace g_class_get_namespace = nullptr;
FnClassGetMethods g_class_get_methods = nullptr;
FnMethodGetName g_method_get_name = nullptr;
FnClassGetFields g_class_get_fields = nullptr;
FnFieldGetName g_field_get_name = nullptr;
FnFieldGetOffset g_field_get_offset = nullptr;

struct ModuleInfo {
    uintptr_t base = 0;
    std::string path;
};

ModuleInfo FindModule(const std::string& module_name) {
    std::ifstream maps("/proc/self/maps");
    std::string line;
    while (std::getline(maps, line)) {
        if (line.find(module_name) != std::string::npos) {
            std::istringstream iss(line);
            std::string addr_range, perms, offset, dev, inode, path;
            iss >> addr_range >> perms >> offset >> dev >> inode >> path;
            auto dash = addr_range.find('-');
            if (dash != std::string::npos) {
                ModuleInfo info;
                info.base = std::stoull(addr_range.substr(0, dash), nullptr, 16);
                info.path = path;
                return info;
            }
        }
    }
    return {};
}

bool FileExists(const std::string& path) {
    std::ifstream f(path);
    return f.good();
}

} // namespace

bool Resolver::Initialize(const std::string& lib_name, const std::string& package_name) {
    (void)package_name;
    if (initialized_) return true;

    const auto mod = FindModule(lib_name);
    if (mod.base == 0) return false;
    base_addr_ = mod.base;

    const char* target_path = mod.path.empty() ? lib_name.c_str() : mod.path.c_str();
    void* handle = dlopen(target_path, RTLD_NOLOAD);
    if (!handle) {
        handle = dlopen(lib_name.c_str(), RTLD_NOLOAD);
    }
    if (!handle) return false;

    g_domain_get = reinterpret_cast<FnDomainGet>(dlsym(handle, "il2cpp_domain_get"));
    g_domain_get_assemblies = reinterpret_cast<FnDomainGetAssemblies>(dlsym(handle, "il2cpp_domain_get_assemblies"));
    g_assembly_get_image = reinterpret_cast<FnAssemblyGetImage>(dlsym(handle, "il2cpp_assembly_get_image"));
    g_class_from_name = reinterpret_cast<FnClassFromName>(dlsym(handle, "il2cpp_class_from_name"));
    g_class_get_method = reinterpret_cast<FnClassGetMethodFromName>(dlsym(handle, "il2cpp_class_get_method_from_name"));
    g_image_get_class_count = reinterpret_cast<FnImageGetClassCount>(dlsym(handle, "il2cpp_image_get_class_count"));
    g_image_get_class = reinterpret_cast<FnImageGetClass>(dlsym(handle, "il2cpp_image_get_class"));
    g_class_get_name = reinterpret_cast<FnClassGetName>(dlsym(handle, "il2cpp_class_get_name"));
    g_class_get_namespace = reinterpret_cast<FnClassGetNamespace>(dlsym(handle, "il2cpp_class_get_namespace"));
    g_class_get_methods = reinterpret_cast<FnClassGetMethods>(dlsym(handle, "il2cpp_class_get_methods"));
    g_method_get_name = reinterpret_cast<FnMethodGetName>(dlsym(handle, "il2cpp_method_get_name"));
    g_class_get_fields = reinterpret_cast<FnClassGetFields>(dlsym(handle, "il2cpp_class_get_fields"));
    g_field_get_name = reinterpret_cast<FnFieldGetName>(dlsym(handle, "il2cpp_field_get_name"));
    g_field_get_offset = reinterpret_cast<FnFieldGetOffset>(dlsym(handle, "il2cpp_field_get_offset"));

    if (!(g_domain_get && g_domain_get_assemblies && g_assembly_get_image &&
          g_class_from_name && g_class_get_method)) {
        return false;
    }

    auto* dom = g_domain_get();
    size_t asm_count = 0;
    if (!dom || !g_domain_get_assemblies(dom, &asm_count) || asm_count == 0) {
        return false;
    }

    initialized_ = true;
    return true;
}

uintptr_t Resolver::BaseAddress() { return base_addr_; }

Il2CppClass* Resolver::FindClass(const char* image_name, const char* namespaze, const char* class_name) {
    if (!initialized_) return nullptr;
    auto* domain = g_domain_get();
    if (!domain) return nullptr;

    size_t count = 0;
    const auto** assemblies = g_domain_get_assemblies(domain, &count);
    for (size_t i = 0; i < count; ++i) {
        const auto* img = g_assembly_get_image(assemblies[i]);
        if (!img) continue;
        // Image name matching can be added once Il2CppImage struct offset is verified in dump.cs
        (void)image_name;
        if (auto* klass = g_class_from_name(img, namespaze, class_name)) {
            return klass;
        }
    }
    return nullptr;
}

const MethodInfo* Resolver::FindMethod(Il2CppClass* klass, const char* method_name, int arg_count) {
    if (!initialized_ || !klass) return nullptr;
    return g_class_get_method(klass, method_name, arg_count);
}

uintptr_t Resolver::ResolveMethodAddress(const char* image_name,
                                         const char* namespaze,
                                         const char* class_name,
                                         const char* method_name,
                                         int arg_count) {
    auto* klass = FindClass(image_name, namespaze, class_name);
    const auto* method = FindMethod(klass, method_name, arg_count);
    if (!method) return 0;
    // First pointer in MethodInfo is methodPointer on Unity IL2CPP ARM64
    return *reinterpret_cast<const uintptr_t*>(method);
}

bool Resolver::DumpTargetClasses(const std::string& out_path) {
    if (!initialized_ || !g_image_get_class_count || !g_image_get_class ||
        !g_class_get_name || !g_class_get_methods || !g_method_get_name) {
        return false;
    }

    const std::vector<std::string> targets = {
        "LGameActorMgr", "LActorRoot", "ActorLinker", "LVActorLinker",
        "LSkillComponent", "CSkillButtonManager", "BaseSkill", "SkinResourceHelper",
        "CameraSystem", "FogOfWar", "HeroSelectNormalWindow"
    };

    std::ofstream out(out_path, std::ios::trunc);
    if (!out.is_open()) return false;

    out << "// libil2cpp.so base: 0x" << std::hex << base_addr_ << std::dec << "\n\n";
    auto* domain = g_domain_get();
    size_t asm_count = 0;
    const auto** assemblies = g_domain_get_assemblies(domain, &asm_count);

    for (size_t i = 0; i < asm_count; ++i) {
        const auto* img = g_assembly_get_image(assemblies[i]);
        if (!img) continue;
        size_t cls_count = g_image_get_class_count(img);
        for (size_t c = 0; c < cls_count; ++c) {
            auto* klass = g_image_get_class(img, c);
            if (!klass) continue;
            const char* cname = g_class_get_name(klass);
            if (!cname) continue;
            std::string name_str(cname);
            bool matched = false;
            for (const auto& t : targets) {
                if (name_str.find(t) != std::string::npos) {
                    matched = true;
                    break;
                }
            }
            if (!matched) continue;

            const char* ns = g_class_get_namespace ? g_class_get_namespace(klass) : "";
            out << "class " << (ns ? ns : "") << "." << name_str << " {\n";
            if (g_class_get_fields && g_field_get_name && g_field_get_offset) {
                void* f_iter = nullptr;
                while (void* fld = g_class_get_fields(klass, &f_iter)) {
                    out << "  field " << g_field_get_name(fld)
                        << " // 0x" << std::hex << g_field_get_offset(fld) << std::dec << "\n";
                }
            }
            void* m_iter = nullptr;
            while (const auto* m = g_class_get_methods(klass, &m_iter)) {
                uintptr_t ptr = *reinterpret_cast<const uintptr_t*>(m);
                uintptr_t rva = (ptr >= base_addr_) ? (ptr - base_addr_) : 0;
                out << "  method " << g_method_get_name(m)
                    << " // RVA: 0x" << std::hex << rva << std::dec << "\n";
            }
            out << "}\n\n";
        }
    }
    return true;
}

} // namespace vortex::il2cpp
