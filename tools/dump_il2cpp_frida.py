import frida
import sys

JS_CODE = r"""
const mod = Process.findModuleByName("libil2cpp.so");
if (!mod) {
    send({ error: "libil2cpp.so not found in process" });
} else {
    const exp = (name, ret, args) => {
        const addr = mod.findExportByName(name);
        if (!addr) throw new Error("Missing export: " + name);
        return new NativeFunction(addr, ret, args);
    };

    const domain_get = exp("il2cpp_domain_get", "pointer", []);
    const domain_get_assemblies = exp("il2cpp_domain_get_assemblies", "pointer", ["pointer", "pointer"]);
    const assembly_get_image = exp("il2cpp_assembly_get_image", "pointer", ["pointer"]);
    const image_get_name = exp("il2cpp_image_get_name", "pointer", ["pointer"]);
    const image_get_class_count = exp("il2cpp_image_get_class_count", "uint32", ["pointer"]);
    const image_get_class = exp("il2cpp_image_get_class", "pointer", ["pointer", "uint32"]);
    const class_get_name = exp("il2cpp_class_get_name", "pointer", ["pointer"]);
    const class_get_namespace = exp("il2cpp_class_get_namespace", "pointer", ["pointer"]);
    const class_get_methods = exp("il2cpp_class_get_methods", "pointer", ["pointer", "pointer"]);
    const method_get_name = exp("il2cpp_method_get_name", "pointer", ["pointer"]);
    const method_get_param_count = exp("il2cpp_method_get_param_count", "uint32", ["pointer"]);
    const class_get_fields = exp("il2cpp_class_get_fields", "pointer", ["pointer", "pointer"]);
    const field_get_name = exp("il2cpp_field_get_name", "pointer", ["pointer"]);
    const field_get_offset = exp("il2cpp_field_get_offset", "uint32", ["pointer"]);

    const targets = [
        "LGameActorMgr", "LActorRoot", "ActorLinker", "LVActorLinker", "ActorManager",
        "LSkillComponent", "CSkillButtonManager", "BaseSkill", "BuffSkill", "SkillSlot",
        "SkinResourceHelper", "HeroSelectNormalWindow", "CHeroSelectBaseSystem",
        "CameraSystem", "FogOfWar", "MiniMap", "HeroWrapperData", "LHeroWrapper"
    ];

    const domain = domain_get();
    const sizePtr = Memory.alloc(8);
    const assemblies = domain_get_assemblies(domain, sizePtr);
    const count = sizePtr.readU32();
    const iter = Memory.alloc(8);

    const results = [];
    for (let i = 0; i < count; i++) {
        const asm = assemblies.add(i * Process.pointerSize).readPointer();
        const img = assembly_get_image(asm);
        const imgName = image_get_name(img).readUtf8String();
        const clsCount = image_get_class_count(img);
        for (let c = 0; c < clsCount; c++) {
            const klass = image_get_class(img, c);
            if (klass.isNull()) continue;
            const clsName = class_get_name(klass).readUtf8String();
            if (!targets.some(t => clsName === t || clsName.indexOf(t) !== -1)) continue;
            const ns = class_get_namespace(klass).readUtf8String();

            const fields = [];
            iter.writePointer(NULL);
            while (true) {
                const f = class_get_fields(klass, iter);
                if (f.isNull()) break;
                fields.push({
                    name: field_get_name(f).readUtf8String(),
                    offset: "0x" + field_get_offset(f).toString(16)
                });
            }

            const methods = [];
            iter.writePointer(NULL);
            while (true) {
                const m = class_get_methods(klass, iter);
                if (m.isNull()) break;
                const mPtr = m.readPointer();
                const rva = mPtr.isNull() ? "0x0" : "0x" + mPtr.sub(mod.base).toString(16);
                methods.push({
                    name: method_get_name(m).readUtf8String(),
                    params: method_get_param_count(m),
                    rva: rva
                });
            }

            results.push({ image: imgName, namespace: ns, class: clsName, fields, methods });
        }
    }
    send({ base: mod.base.toString(), count: results.length, classes: results });
}
"""


def main():
    dev = frida.get_device_manager().add_remote_device("127.0.0.1:27042")
    session = dev.attach(4710)
    script = session.create_script(JS_CODE)
    out_path = r"D:\Dự án Liên Quân\build\re\dump_v1.64.1.14.txt"

    def on_message(message, data):
        if message["type"] == "send":
            payload = message["payload"]
            if "error" in payload:
                print("ERROR:", payload["error"])
                return
            with open(out_path, "w", encoding="utf-8") as f:
                f.write(f"// libil2cpp.so base: {payload['base']} | matched classes: {payload['count']}\n\n")
                for c in payload["classes"]:
                    f.write(f"// Image: {c['image']}\n")
                    f.write(f"class {c['namespace']}.{c['class']}\n{{\n")
                    for fld in c["fields"]:
                        f.write(f"    field {fld['name']} // {fld['offset']}\n")
                    for m in c["methods"]:
                        f.write(f"    method {m['name']}(params={m['params']}) // RVA: {m['rva']}\n")
                    f.write("}\n\n")
            print(f"Dumped {payload['count']} classes to {out_path}")
        else:
            print("MSG:", message)

    script.on("message", on_message)
    script.load()
    session.detach()


if __name__ == "__main__":
    main()
