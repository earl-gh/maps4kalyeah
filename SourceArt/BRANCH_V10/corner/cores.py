"""Share slow looks between the processor cores. Each job makes its own random numbers, so the answer is the same on one core or many."""
import multiprocessing
import os

JOB = None


def _run(item):
    return JOB(item)


def spread(job, items):
    """[job(i) for i in items], on all cores where the system can copy a running process (Linux). A job may read models but not change them."""
    global JOB
    items, cores = list(items), os.cpu_count() or 1
    if cores < 2 or "fork" not in multiprocessing.get_all_start_methods():
        return [job(i) for i in items]
    JOB = job
    with multiprocessing.get_context("fork").Pool(cores) as pool:
        return pool.map(_run, items, chunksize=1)
