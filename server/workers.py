"""Two reusable, spawned calculation workers with per-request hard deadlines.

No thread can execute two jobs in the same worker. A timeout/crash retires the
worker before reuse; workers also retire after a bounded number of requests.
The protocol is private trusted-process IPC, never a browser pickle endpoint.
"""
import multiprocessing as mp
import os
from queue import Empty, LifoQueue
from threading import Event
from time import monotonic


def calculation_loop(connection, max_jobs):
    os.environ.pop('OPENROUTER_API_KEY', None)
    from server.engine import dispatch
    try:
        for _ in range(max_jobs):
            kind, data = connection.recv()
            try:
                response = {'ok': True, 'result': dispatch(kind, data)}
            except ValueError as error:
                response = {'ok': False, 'error': str(error)}
            except Exception:
                response = {'ok': False, 'error': 'computation_error'}
            connection.send(response)
    except (EOFError, BrokenPipeError, ConnectionResetError):
        pass
    finally:
        connection.close()


class WorkerSlot:
    def __init__(self, target, max_jobs):
        self.target = target
        self.max_jobs = max_jobs
        self.process = self.connection = None
        self.jobs = 0

    def stop(self):
        if self.connection is not None:
            self.connection.close()
        if self.process is not None and self.process.pid is not None:
            if self.process.is_alive():
                self.process.terminate()
            self.process.join(timeout=1)
            if self.process.is_alive():
                self.process.kill()
                self.process.join(timeout=1)
        self.process = self.connection = None
        self.jobs = 0

    def execute(self, kind, data, timeout):
        deadline = monotonic()+timeout
        reused = self.process is not None and self.process.is_alive() and self.jobs < self.max_jobs
        try:
            if not reused:
                self.stop()
                context = mp.get_context('spawn')
                self.connection, child = context.Pipe()
                self.process = context.Process(target=self.target,args=(child,self.max_jobs),daemon=True)
                self.process.start()
                child.close()
            self.connection.send((kind,data))
            if not self.connection.poll(max(0,deadline-monotonic())):
                self.stop()
                return {'ok':False,'error':'timeout'},reused
            result = self.connection.recv()
            self.jobs += 1
            if self.jobs >= self.max_jobs:
                self.stop()
            return result,reused
        except (EOFError, BrokenPipeError, ConnectionResetError, OSError, ValueError):
            self.stop()
            return {'ok':False,'error':'worker_error'},reused


class WorkerPool:
    def __init__(self, size=2, max_jobs=64, target=calculation_loop):
        self.closed = Event()
        self.slots = [WorkerSlot(target,max_jobs) for _ in range(size)]
        self.available = LifoQueue()
        for slot in self.slots:
            self.available.put(slot)

    def run(self, kind, data, timeout=20):
        if self.closed.is_set():
            return {'ok':False,'error':'worker_error'},False
        try:
            slot = self.available.get_nowait()
        except Empty:
            return {'ok':False,'error':'busy'},False
        try:
            return slot.execute(kind,data,timeout)
        finally:
            self.available.put(slot)

    def close(self):
        self.closed.set()
        for slot in self.slots:
            slot.stop()
