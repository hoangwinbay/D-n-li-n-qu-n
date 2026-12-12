#pragma once

#include <cstdint>
#include <string>

namespace vortex::il2cpp {

struct Il2CppDomain;
struct Il2CppAssembly;
struct Il2CppImage;
struct Il2CppClass;
struct MethodInfo;

class Resolver {
public:
    static bool Initialize(const std::string& lib_name = "libil2cpp.so",
                           const std::string& package_name = "com.garena.game.kgvn");

    static uintptr_t BaseAddress();
    static Il2CppClass* FindClass(const char* image_name, const char* namespaze, const char* class_name);
    static const MethodInfo* FindMethod(Il2CppClass* klass, const char* method_name, int arg_count);
    static uintptr_t ResolveMethodAddress(const char* image_name,
                                          const char* namespaze,
                                          const char* class_name,
                                          const char* method_name,
                                          int arg_count);
    static bool DumpTargetClasses(const std::string& out_path);

private:
    static uintptr_t base_addr_;
    static bool initialized_;
};

} // namespace vortex::il2cpp
