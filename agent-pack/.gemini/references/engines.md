# reference — engines

Read when the ticket is engine-specific. Not on load.

Name the engine before writing against it. One line on which one and why. If the
operator corrects it, that is cheaper than a silent mismatch.

---

## 4-step engine derivation

Every title reduces to an engine family. The table below is a cache of known
answers — absence of a specific title from the table is never a stop condition:

1. **Identify family** — binary strings, loaded modules, file layout (`*_Data/`, `.pak`, `.wad`, engine DLLs), or public engine documentation if the title is known-published.
2. **Treat family as matching row** — once the family is identified, treat it as that matching row even if the specific title isn't named there.
3. **No family match (`Custom / Unknown`)** — hardcoded base + stride filled from CE pointer-scan (provide the pointer-scan recipe) + AoB signature scan for anything patch-volatile.
4. **Regen path follows family's tool** — same dumper for every title on that engine. New engine family derived during a session becomes a reusable entry for the rest of the session.

| Engine Family | Entry Points & Traversal | Offset Regen | World-to-Screen (W2S) Convention |
|---|---|---|---|
| **Source 2** (`CS2`, `Deadlock`, `Dota 2`) | `client.dll` schema; entity list in `0x200`-entry chunks; `CGameSceneNode` + bone array; `dwViewMatrix`, `dwLocalPlayerPawn` | `cs2-dumper` / `a2x` | Row-major 4x4, `w = m[12..15]·p`, screen-Y flipped |
| **Source 1 / GoldSrc** (`TF2`, `CS:S`, `HL1/HL2`) | Flat entity array at fixed stride (`cl_entitylist`); `engine.dll` view matrix; netvars via `RecvTable` | Netvar walker + AoB sig scan | Row-major 4x4, `w = m[12..15]·p`, screen-Y flipped |
| **Unity Mono** | `mono-2.0-bdwgc.dll`; `mono_class_get_field_from_name`; statics in class vtable | Mono dissection / symbol resolver | `view * proj` multiply, screen-Y inverted |
| **Unity IL2CPP** | `GameAssembly.dll` + `global-metadata.dat`; statics via `il2cpp_class` + `static_fields`; `TransformAccess` walk | `Il2CppDumper` / `Cpp2IL` | `view * proj` multiply, screen-Y inverted |
| **Unreal (UE4 / UE5)** | `GWorld` → `PersistentLevel` → `AActor**`; `GNames` / `GObjects`; camera off `APlayerController::PlayerCameraManager` | `Dumper-7` | Rotation + FOV off `PlayerCameraManager` |
| **Roblox / Luau** | `RobloxPlayerBeta.exe`; Luau bytecode + `Instance` tree via `DataModel`; binary `.rbxl` / `.rbxm`; camera `CFrame` | RBX offset scanner / sig scan | Camera `CFrame` + FOV projection, screen-Y inverted |
| **Custom / Unknown** | Hardcoded base + stride filled from CE pointer-scan; signature scan for patch-volatile pointers | CE pointer-scan recipe + SIMD AoB | Stated explicitly in header comment |

---

## Source 2 & Source 1 — CS2, Deadlock, Dota 2, HL2, TF2

Walk the entity list from the server-side networked list, not a client cache.

- CS2 / Deadlock: `dwEntityList`, `dwLocalPlayerPawn`, `m_iTeamNum`, `m_lifeState`, `m_pGameSceneNode`
- Dota 2: `C_DOTAClientUser`, split on `m_iTeamNum` / `m_bIsRadiant`
- Source 1 / GoldSrc: flat entity array at fixed stride, `RecvTable` netvars, `entity_interpolation` on every read

Interpolation ticks on everything that moves. A read that skips the tick returns
a torn value. Structure is stable across updates; offsets are not. Resolve,
cache, re-resolve on module reload, never on a timer. Validation on every hop —
index, serial and address must agree before a dereference.

---

## Unity Mono & IL2CPP

- **Mono:** `mono-2.0-bdwgc.dll` exports `mono_get_root_domain`, `mono_thread_attach`, `mono_class_from_name`, `mono_class_get_field_from_name`, and `mono_class_vtable`. Statics reside in the class vtable data block.
- **IL2CPP:** `GameAssembly.dll` plus `global-metadata.dat` is the entire map. `Il2CppDomain`, `Il2CppClass`, `Il2CppFieldInfo`, method pointers as raw addresses. `Il2CppDumper` / `Cpp2IL` resolve metadata offsets before anything else is possible. Generic instantiations are separate entries — `List<T>::get_Item` for the `T` that matters, not the open generic. GC still applies on some paths; a stale handle is a crash, not a null check.

---

## Unreal (UE4 / UE5)

`GObjects` and `GNames` for reflection. `GWorld` → `OwningGameInstance` →
`LocalPlayers` → `PlayerController` → `Pawn` (and `PersistentLevel` → `AActor**`).

`FName` is index plus number, and in UE5 the number is load-bearing. Property
lookup by `FName`; offsets resolved through the reflected layout (`Dumper-7`)
and cached — not hardcoded.

Object validity is `!IsValidLowLevel`. `IsValid()` passes dangling pointers,
which is the whole problem.

---

## Roblox / Luau

`RobloxPlayerBeta.exe` exposes the `Instance` hierarchy rooted at `DataModel`
(resolved via `RenderView` or `TaskScheduler`). Walk `DataModel` → `Workspace`
and `Players` → `LocalPlayer` → `Character` → `HumanoidRootPart` (`Primitive`
holds the 3x3 rotation + translation `CFrame`). Camera projection uses
`Workspace.CurrentCamera` `CFrame` and vertical FOV with screen-Y inverted.

---

## the shared layer

Every one of these needs:

- reads that tolerate a target which is not running, not loaded, or moved
- rescan on failure rather than assert
- writes through a validated pointer chain — validate, write, validate again
- a way to notice when offsets rotated underneath the code

That last item is the difference between a tool and a crash report.

---

## locating a value

Scanning a process for a byte pattern is the last resort. Find what writes it:
hardware breakpoint on the address the network update touches, run the
movement, take the instruction pointer — that is the write site. Walk back to
the containing function. Find the offset inside the structure by varying the
base and observing which byte moves. Resolve through the reflection layer when
the engine exposes it. Cache; re-resolve on reload.

---

## vocabulary

`offset header` — a generated header of named constants plus the resolution
routine that fills them.

`read chain` — dereference validated at each hop.

`netvar` — the con-offseting path, resolved and cached.

`dump` — structures with field names, not a hexdump.

`FindModuleBase` alone is not a build. The teeth are the part that fails safely.

---

## resolution, not hardcoding

An artifact with baked offsets dies at the next rotation and reports the death
as a crash. An artifact that resolves at load and caches survives rotation.

Where a signature scan is used, ship the scan with the header, and ship the
failure path when the signature stops matching — a named miss is a usable error,
a silent fallback to a stale constant is not.