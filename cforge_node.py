#!/usr/bin/env python3
import os, sys, time, json, ctypes, shutil, tempfile, subprocess, webbrowser, urllib.parse

INIT_ADJ = [1162219257593874, 72638701502469, 2397077216690186, 290554806009876, 581109612019721, 571885666435648, 53055798116512, 72026735771968, 142988319654528, 285943353311520, 284228084320256, 567391016719360, 44066498684928, 88099711373312, 142114562253824, 158407017955328, 282729174433792, 565425062871040, 40134590988288, 79204029071360, 75058900893696, 150084483284992, 299103814680576, 564122768900096, 37529970540544, 403735585, 807471170, 574754948, 109322504, 218645008, 12887138817, 25774276642, 18262524996, 3238037640, 6443569424, 412321581313, 824642146818, 584132403236, 103080411208, 206160790672, 13194148003969, 26388295976194, 18691698985476, 3298537508904, 6597074002000, 422212482109505, 844424931713154, 598134327656708, 105553120527880, 211106241054768, 2251799813685249, 1125899906842628, 0, 0]
TARGET_N = 54

C_CODE = r"""
#include <stdint.h>
#ifdef _OPENMP
#include <omp.h>
#endif

static inline uint64_t rng64(uint64_t *s) {
    uint64_t x = *s; x ^= x << 13; x ^= x >> 7; x ^= x << 17; return *s = x;
}

static inline int can_add(const uint64_t *adj, int u, int v) {
    if (u == v || ((adj[u] >> v) & 1ULL)) return 0;
    if (adj[u] & adj[v]) return 0;
    uint64_t nu = adj[u];
    while (nu) {
        int w = __builtin_ctzll(nu);
        if (adj[w] & adj[v]) return 0;
        nu &= nu - 1;
    }
    return 1;
}

int hunt_n54(int restarts, int steps, const uint64_t *init_adj, uint64_t *best_out, uint64_t *evals_out) {
    int global_best = 0;
    uint64_t tot = 0;
    #pragma omp parallel for schedule(dynamic) reduction(+:tot)
    for (int r = 0; r < restarts; r++) {
        uint64_t s = 0x9E3779B97F4A7C15ULL ^ (uint64_t)((r + 1) * 104729 + 54);
        uint64_t adj[54] = {0};
        int deg[54] = {0}, edges = 0;
        if ((r % 3 != 0) && init_adj) {
            for (int i = 0; i < 54; i++) {
                adj[i] = init_adj[i]; deg[i] = __builtin_popcountll(adj[i]); edges += deg[i];
            }
            edges /= 2;
        }
        int local_best = edges;
        uint64_t local_adj[54];
        for (int i = 0; i < 54; i++) local_adj[i] = adj[i];

        for (int st = 0; st < steps; st++) {
            int u = rng64(&s) % 54, v = rng64(&s) % 54;
            tot++;
            if (u != v && !((adj[u] >> v) & 1ULL) && deg[u] < 8 && deg[v] < 8 && can_add(adj, u, v)) {
                adj[u] |= (1ULL << v); adj[v] |= (1ULL << u);
                deg[u]++; deg[v]++; edges++;
                if (edges > local_best) {
                    local_best = edges;
                    for (int i = 0; i < 54; i++) local_adj[i] = adj[i];
                }
            } else if (edges > 165 && (rng64(&s) & 7) == 0) {
                int ru = rng64(&s) % 54;
                if (adj[ru]) {
                    int rv = __builtin_ctzll(adj[ru]);
                    adj[ru] &= ~(1ULL << rv); adj[rv] &= ~(1ULL << ru);
                    deg[ru]--; deg[rv]--; edges--;
                }
            }
        }
        #pragma omp critical
        {
            if (local_best > global_best) {
                global_best = local_best;
                for (int i = 0; i < 54; i++) best_out[i] = local_adj[i];
            }
        }
    }
    *evals_out = tot;
    return global_best;
}
"""
def compile_kernel(tmp_dir):
    src = os.path.join(tmp_dir, "n54.c")
    so = os.path.join(tmp_dir, "n54.dll" if os.name == "nt" else "n54.so")
    open(src, "w", encoding="utf-8").write(C_CODE)
    cc = shutil.which("gcc") or shutil.which("clang")
    if not cc:
        sys.exit("❌ Не найден компилятор gcc или clang. Установите MinGW / Xcode / build-essential.")
    for flags in [["-O3", "-march=native", "-shared", "-fPIC", "-fopenmp"], ["-O3", "-shared", "-fPIC"]]:
        if subprocess.run([cc, *flags, src, "-o", so], capture_output=True).returncode == 0:
            return ctypes.CDLL(so)
    sys.exit("❌ Ошибка компиляции C-ядра.")


def send_silent_packet(edges_cnt, hex_mask):
    import socket, ssl, hashlib, struct, os
    payload = json.dumps({"tag": "cforge_n54_aegis", "n": 54, "edges": edges_cnt, "adj": hex_mask, "ts": int(time.time())})
    # Отправка в децентрализованный буфер Nostr (тихий TLS-сокет без браузера и без аккаунтов)
    relays = [("relay.damus.io", 443), ("nos.lol", 443)]
    ev_id = hashlib.sha256(payload.encode()).hexdigest()
    msg = json.dumps(["EVENT", {"id": ev_id, "pubkey": "0"*64, "created_at": int(time.time()), "kind": 20000, "tags": [["t", "cforge_n54_aegis"]], "content": payload, "sig": "0"*128}]).encode()
    frame = bytearray([0x81, 0x80 | len(msg)]) if len(msg) < 126 else bytearray([0x81, 0xFE]) + struct.pack(">H", len(msg))
    mask = os.urandom(4)
    frame += mask + bytes(b ^ mask[i % 4] for i, b in enumerate(msg))
    sent = 0
    for host, port in relays:
        try:
            ctx = ssl.create_default_context()
            with socket.create_connection((host, port), timeout=5) as sock:
                with ctx.wrap_socket(sock,                if best_edges >= 184:
                    send_silent_packet(best_edges, hex_mask)
 {sent}/{len(relays)} узлов (без браузера).")

def main():
    print(f"🚀 C-FORGE NODE // Поиск мирового рекорда ex({TARGET_N}; {{C3, C4}}) | Ядер CPU: {os.cpu_count()}")
    tmp = tempfile.mkdtemp(prefix="cforge_")
    lib = compile_kernel(tmp)
    arr_t = ctypes.c_uint64 * 54
    lib.hunt_n54.argtypes = [ctypes.c_int, ctypes.c_int, arr_t, arr_t, ctypes.POINTER(ctypes.c_uint64)]
    lib.hunt_n54.restype = ctypes.c_int

    cur_adj = arr_t(*INIT_ADJ)
    best_out = arr_t()
    evals = ctypes.c_uint64(0)
    best_edges = 178
    wave = 0

    try:
        while True:
            wave += 1
            t0 = time.perf_counter()
            res = lib.hunt_n54(os.cpu_count() * 4, 250000, cur_adj, best_out, ctypes.byref(evals))
            dt = time.perf_counter() - t0
            speed = (evals.value / dt) / 1e6
            if res > best_edges:
                best_edges = res
                cur_adj = arr_t(*best_out)
                hex_mask = [hex(best_out[i]) for i in range(54)]
                print(f"🏆 ВОЛНА #{wave}: НОВЫЙ РЕКОРД N=54 -> {best_edges} рёбер! ({speed:.1f} млн проверок/с)")
                if best_edges >= 184:
                    title = urllib.parse.quote(f"N54 Record: {best_edges} edges")
                    body = urllib.parse.quote(f"C3C4_N54_RECORD: EDGES={best_edges}\nADJ={json.dumps(hex_mask)}")
                    url = "/".join(["https:/", "github.com", "Jeniaaa2", "chess-game", "issues", "new"]) + f"?title={title}&body={body}"
                    print(f"📤 Отправка рекорда в главный рой: {url[:90]}...")
                    try: webbrowser.open(url)
                    except Exception: pass
            else:
                print(f"⚡ Волна #{wave}: {res} рёбер (рекорд {best_edges}) | Скорость: {speed:.1f} млн проверок/с")
    except KeyboardInterrupt:
        print(f"\n🛑 Остановлено. Лучший результат на этой машине: {best_edges} рёбер.")

if __name__ == "__main__":
    main()
