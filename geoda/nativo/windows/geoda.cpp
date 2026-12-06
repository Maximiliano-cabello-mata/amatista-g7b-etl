#define NOMINMAX
#include <windows.h>
#include <shlobj.h>
#include <chrono>
#include <cwchar>
#include <fstream>
#include <filesystem>
#include <iostream>
#include <stdexcept>
#include <string>
#include <system_error>
#include <utility>
#include <vector>
#include "geoda/nucleo_v1.h"

namespace fs = std::filesystem;

static void fallo_windows(const char* operacion) {
    throw std::system_error(static_cast<int>(GetLastError()), std::system_category(), operacion);
}

static fs::path carpeta_programa() {
    std::wstring ruta(32768, L'\0');
    DWORD n = GetModuleFileNameW(nullptr, ruta.data(), static_cast<DWORD>(ruta.size()));
    if (!n || n >= ruta.size()) fallo_windows("Ruta de Geoda.exe");
    ruta.resize(n);
    return fs::path(ruta).parent_path();
}

static fs::path carpeta_conocida(REFKNOWNFOLDERID id) {
    PWSTR ruta = nullptr;
    if (FAILED(SHGetKnownFolderPath(id, 0, nullptr, &ruta)))
        throw std::runtime_error("Windows no pudo localizar la carpeta solicitada.");
    fs::path carpeta(ruta);
    CoTaskMemFree(ruta);
    return carpeta;
}

static fs::path blender_instalado() {
    const auto carpeta = carpeta_conocida(FOLDERID_ProgramFiles) / L"Blender Foundation";
    fs::path mejor;
    std::pair<int, int> version{};
    if (fs::is_directory(carpeta)) {
        for (const auto& entrada : fs::directory_iterator(carpeta)) {
            int mayor = 0, menor = 0;
            const auto nombre = entrada.path().filename().wstring();
            const auto exe = entrada.path() / L"blender.exe";
            if (std::swscanf(nombre.c_str(), L"Blender %d.%d", &mayor, &menor) == 2 &&
                fs::is_regular_file(exe) && std::make_pair(mayor, menor) > version) {
                version = {mayor, menor};
                mejor = exe;
            }
        }
    }
    if (mejor.empty()) throw std::runtime_error("Indica Blender con --blender \"ruta\\blender.exe\".");
    return mejor;
}

// Reglas de CommandLineToArgvW para espacios, comillas y barras finales.
static std::wstring argumento(const std::wstring& valor) {
    std::wstring s = L"\"";
    unsigned barras = 0;
    for (wchar_t c : valor) {
        if (c == L'\\') { ++barras; continue; }
        if (c == L'"') s.append(barras + 1, L'\\');
        s.append(barras, L'\\');
        s += c;
        barras = 0;
    }
    s.append(2 * barras, L'\\');
    return s + L"\"";
}

static int ejecutar(const fs::path& exe, const std::vector<std::wstring>& args) {
    std::wstring linea = argumento(exe.wstring());
    for (const auto& a : args) linea += L" " + argumento(a);
    STARTUPINFOW inicio{};
    inicio.cb = sizeof(inicio);
    PROCESS_INFORMATION proceso{};
    if (!CreateProcessW(exe.c_str(), linea.data(), nullptr, nullptr, FALSE, 0, nullptr,
                        nullptr, &inicio, &proceso)) fallo_windows("Abrir Blender");
    CloseHandle(proceso.hThread);
    DWORD codigo = 1;
    const auto espera = WaitForSingleObject(proceso.hProcess, INFINITE);
    const bool termino = espera == WAIT_OBJECT_0 && GetExitCodeProcess(proceso.hProcess, &codigo);
    CloseHandle(proceso.hProcess);
    if (!termino) throw std::runtime_error("No se pudo leer el resultado de Blender.");
    return static_cast<int>(codigo);
}

struct Biblioteca {
    HMODULE handle;
    explicit Biblioteca(const fs::path& dll) : handle(LoadLibraryExW(dll.c_str(), nullptr,
            LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_SYSTEM32)) {
        if (!handle) fallo_windows("Cargar la biblioteca del motor");
    }
    ~Biblioteca() { FreeLibrary(handle); }
    Biblioteca(const Biblioteca&) = delete;
    Biblioteca& operator=(const Biblioteca&) = delete;
};

struct Motor {
    std::string version;
    bool malla;
};

static Motor probar_motor(const fs::path& dll) {
    Biblioteca lib(dll);
    auto medir = reinterpret_cast<decltype(&geoda_medir_v1)>(GetProcAddress(lib.handle, "geoda_medir_v1"));
    auto evaluar = GetProcAddress(lib.handle, "geoda_evaluar_v1");
    bool malla = GetProcAddress(lib.handle, "geoda_simplificar_v1") != nullptr;
    auto consultar = reinterpret_cast<decltype(&geoda_consultar_motor_v1)>(
        GetProcAddress(lib.handle, "geoda_consultar_motor_v1"));
    Motor motor{"anterior sin version declarada", malla};
    if (consultar) {
        uint32_t capacidades = 0;
        const char* version = consultar(1, &capacidades);
        if (!version || !*version) throw std::runtime_error("Motor incompatible con la ABI 1 de Geoda.");
        if (!(capacidades & GEODA_CAP_VISTA) || ((capacidades & GEODA_CAP_MALLA) && !malla))
            throw std::runtime_error("Las capacidades de la ABI 1 no coinciden con la biblioteca.");
        motor = {version, (capacidades & GEODA_CAP_MALLA) != 0};
    }
    if (!medir || !evaluar) throw std::runtime_error("El motor carece de la interfaz de vista v1.");
    GeodaMarcaV1 marcas[121]{};
    for (unsigned i = 0; i < 121; ++i) marcas[i] = {1000ULL + 40000ULL * i, 1, 1};
    GeodaVentanaV1 ventana{};
    if (medir(marcas, 121, &ventana) != 40000 || ventana.cantidad != 120)
        throw std::runtime_error("La biblioteca no paso la autoprueba de la vista.");
    return motor;
}

static int principal(int argc, wchar_t** argv) {
    const auto base = carpeta_programa();
    auto dll = base / L"lib" / L"geoda_vista.dll";
    fs::path blender, escena, salida;
    bool autoprueba = false;
    for (int i = 1; i < argc; ++i) {
        const std::wstring op = argv[i];
        if (op == L"--ayuda" || op == L"--help") {
            std::wcout << L"Geoda.exe [--blender ruta.exe] [--escena archivo.blend] [--salida carpeta]\n"
                          L"Geoda.exe [--motor ruta.dll] [--autoprueba]\n";
            return 0;
        }
        if (op == L"--autoprueba") {
            autoprueba = true;
            continue;
        }
        if ((op != L"--motor" && op != L"--blender" && op != L"--escena" && op != L"--salida") || i + 1 >= argc)
            throw std::runtime_error("Opcion invalida. Consulta --ayuda.");
        fs::path valor = fs::absolute(argv[++i]);
        if (op == L"--motor") dll = valor;
        else if (op == L"--blender") blender = valor;
        else if (op == L"--escena") escena = valor;
        else salida = valor;
    }
    const auto motor = probar_motor(dll);
    std::cout << "Geoda " << motor.version << " | ABI 1 | vista"
              << (motor.malla ? " + malla" : " sola") << std::endl;
    if (autoprueba) {
        std::cout << "Autoprueba OK: 120 intervalos, P95 sintetico de 40 ms." << std::endl;
        return 0;
    }
    if (blender.empty()) blender = blender_instalado();
    if (!fs::is_regular_file(blender)) throw std::runtime_error("No se encontro blender.exe.");
    if (!escena.empty() && !fs::is_regular_file(escena)) throw std::runtime_error("No se encontro la escena.");
    const auto script = base / L"ensayo/tests/blender_vista.py";
    if (!fs::is_regular_file(script)) throw std::runtime_error("Extrae el paquete completo antes de iniciar.");
    if (salida.empty()) salida = carpeta_conocida(FOLDERID_Documents) / L"Geoda";
    fs::create_directories(salida);
    auto ms = std::chrono::duration_cast<std::chrono::milliseconds>(
        std::chrono::system_clock::now().time_since_epoch()).count();
    auto informe = salida / (L"geoda-" + std::to_wstring(ms) + L"-" + std::to_wstring(GetCurrentProcessId()) + L".json");
    std::vector<std::wstring> args{L"--factory-startup", L"--disable-autoexec", L"-p", L"80", L"80", L"960", L"640"};
    if (!escena.empty()) args.push_back(escena.wstring());
    args.insert(args.end(), {L"--python-exit-code", L"2", L"--python", script.wstring(),
                             L"--", dll.wstring()});
    if (motor.malla) args.push_back(L"--malla");
    args.insert(args.end(), {L"--informe", informe.wstring()});
    std::wcout << L"Geoda abrira una instancia de Blender. Deja la ventana visible sin mover la vista.\n"
               << L"Informe: " << informe.wstring() << std::endl;
    int codigo = ejecutar(blender, args);
    if (codigo != 0 || !fs::is_regular_file(informe)) {
        std::wcerr << L"El ensayo termino sin un informe completo. Codigo de Blender: " << codigo << L"\n";
        return codigo ? codigo : 1;
    }
    auto resumen = informe;
    std::ifstream tabla(resumen.replace_extension(L".txt"));
    if (tabla) {
        std::string linea;
        while (std::getline(tabla, linea)) std::cout << linea << '\n';
    }
    std::wcout << L"Medicion completada. " << informe.wstring() << std::endl;
    return 0;
}

int wmain(int argc, wchar_t** argv) {
    int codigo = 1;
    try { codigo = principal(argc, argv); }
    catch (const std::exception& e) { std::cerr << "Geoda: " << e.what() << std::endl; }
    DWORD proceso;
    if (argc == 1 && GetConsoleProcessList(&proceso, 1) == 1) {
        std::wcout << L"Pulsa Intro para cerrar." << std::endl;
        std::wstring respuesta;
        std::getline(std::wcin, respuesta);
    }
    return codigo;
}
