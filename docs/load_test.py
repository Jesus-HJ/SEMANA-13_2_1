"""Prueba de carga con ritmo objetivo para el endpoint público del catálogo.

Ejemplo (10 000 solicitudes distribuidas en una hora):
    python docs/load_test.py --requests 10000 --duration-seconds 3600 --workers 8

No se ejecuta automáticamente porque envía tráfico al servidor indicado. Ejecutar
en staging y revisar los 429: los throttles de producción limitan por cliente.
"""
import argparse
import statistics
import time
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.error import URLError
from urllib.request import Request, urlopen


def request_once(url, scheduled_at):
    delay = scheduled_at - time.perf_counter()
    if delay > 0:
        time.sleep(delay)
    started = time.perf_counter()
    try:
        with urlopen(Request(url, headers={'Accept': 'application/json'}), timeout=10) as response:
            response.read()
            return response.status, time.perf_counter() - started
    except URLError as exc:
        return getattr(exc, 'code', 0) or 0, time.perf_counter() - started


def percentile(values, fraction):
    ordered = sorted(values)
    return ordered[min(int((len(ordered) - 1) * fraction), len(ordered) - 1)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:8000/api/libros/')
    parser.add_argument('--requests', type=int, default=10000)
    parser.add_argument('--duration-seconds', type=int, default=3600)
    parser.add_argument('--workers', type=int, default=8)
    args = parser.parse_args()
    if args.requests < 1 or args.workers < 1 or args.duration_seconds < 1:
        parser.error('--requests, --workers y --duration-seconds deben ser positivos')

    started = time.perf_counter()
    results = []
    interval = args.duration_seconds / args.requests
    with ThreadPoolExecutor(max_workers=args.workers) as pool:
        futures = [
            pool.submit(request_once, args.url, started + index * interval)
            for index in range(args.requests)
        ]
        for future in as_completed(futures):
            results.append(future.result())
    elapsed = time.perf_counter() - started
    latencies = [latency for _, latency in results]
    statuses = {}
    for status, _ in results:
        statuses[status] = statuses.get(status, 0) + 1
    print(f'Requests: {len(results)} | duración: {elapsed:.2f}s | ritmo configurado: {args.requests / args.duration_seconds * 3600:.0f} req/h')
    print(f'Estado HTTP: {statuses}')
    print(f'Latencia: promedio={statistics.mean(latencies)*1000:.1f}ms p95={percentile(latencies, .95)*1000:.1f}ms p99={percentile(latencies, .99)*1000:.1f}ms')
    print('Objetivo de referencia: 10 000 solicitudes/hora ≈ 2.78 req/s; esto no implica cumplimiento.')


if __name__ == '__main__':
    main()
