"""Regression checks for bounded, non-blocking detector previews."""
import os
import queue
import subprocess
import sys
import threading
from types import SimpleNamespace

import pandas as pd
import pytest

from outlierlab.core.detectors.base import RunResult
from outlierlab.core.registry import make_default_spec
from outlierlab.gui import detectors_tab
from outlierlab.gui.detectors_tab import _PreviewRequest, _preview_worker


def test_preview_worker_returns_results_and_errors_without_tk(monkeypatch):
    threads = []

    def fit(series, seed, **params):
        threads.append(threading.get_ident())
        assert seed == 42 and params['pen'] == 10
        if series.empty:
            raise ValueError('empty preview')
        return RunResult('pelt', 'PELT', 'change', [(2, 2)])

    monkeypatch.setattr(detectors_tab, 'create_detector', lambda key: SimpleNamespace(fit_detect=fit))
    requests, responses = queue.Queue(), queue.Queue()
    worker = threading.Thread(target=_preview_worker, args=(requests, responses))
    worker.start()
    good = _PreviewRequest(1, make_default_spec('pelt'), pd.Series(range(10)), 42)
    bad = _PreviewRequest(2, make_default_spec('pelt'), pd.Series(dtype=float), 42)
    requests.put(good)
    requests.put(bad)
    requests.put(None)
    request, result, error = responses.get(timeout=10)
    assert request is good and result.alarms == [(2, 2)] and not error
    request, result, error = responses.get(timeout=10)
    assert request is bad and result is None and error == 'empty preview'
    worker.join(timeout=10)
    assert not worker.is_alive()
    assert all(ident != threading.get_ident() for ident in threads)


def test_large_csv_load_stays_responsive_and_discards_old_preview():
    if sys.platform not in ('win32', 'darwin') and not os.environ.get('DISPLAY'):
        pytest.skip('GUI regression requires a display')
    code = r'''
import threading,time
from unittest.mock import patch
import numpy as np
import pandas as pd
from outlierlab.gui.app import App
from outlierlab.core.detectors.base import RunResult
from outlierlab.gui.detectors_tab import PREVIEW_MAX_SAMPLES
from types import SimpleNamespace
started,release=threading.Event(),threading.Event()
calls=[]
main_thread=threading.get_ident()
def create(key):
    def fit(series,seed,**params):
        calls.append((key,len(series),threading.get_ident(),series.iloc[0],dict(params)))
        started.set()
        assert release.wait(10), 'preview test was not released'
        return RunResult(key,key,'change',[(10,10)])
    return SimpleNamespace(fit_detect=fit)
with patch('outlierlab.gui.detectors_tab.create_detector',side_effect=create):
    app=App()
    app.withdraw()
    errors=[]
    app.report_callback_exception=lambda kind,value,tb:errors.append(str(value))
    data=app.tab_frames['Data']
    frame=app.tab_frames['Detectors']
    raw=pd.DataFrame({'value':np.arange(22695,dtype=float)},index=pd.date_range('2013-12-02',periods=22695,freq='5min',name='timestamp'))
    with patch('outlierlab.gui.data_tab.filedialog.askopenfilename',return_value='machine_temperature_system_failure.csv'),patch('outlierlab.gui.data_tab.load_csv',return_value=raw):
        data.open_csv()
    assert started.wait(5)
    assert calls[0][1] == PREVIEW_MAX_SAMPLES
    assert calls[0][2] != main_thread
    assert len(app.app_state.series) == 22695
    assert not app.app_state.results
    # Tk must process a callback while detector fitting is still blocked.
    heartbeat=[]
    app.after(0,lambda:heartbeat.append(True))
    app.update()
    assert heartbeat and not release.is_set()
    # A new dataset invalidates the in-flight result and snapshots its own data.
    raw2=raw.copy()
    raw2['value']+=100
    with patch('outlierlab.gui.data_tab.filedialog.askopenfilename',return_value='second.csv'),patch('outlierlab.gui.data_tab.load_csv',return_value=raw2):
        data.open_csv()
    release.set()
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        app.update()
        if frame._preview_canvas is not None and len(calls)>=2:
            break
        time.sleep(.01)
    assert frame._preview_canvas is not None
    assert calls[-1][3] == 100
    plotted=frame._preview_canvas.figure.axes[0].lines[0].get_ydata()
    assert plotted[0] == 100, 'stale preview overwrote the new dataset'
    assert all(c[1] <= PREVIEW_MAX_SAMPLES for c in calls)
    assert not app.app_state.results
    app.destroy()
    assert not errors,errors
'''
    completed = subprocess.run(
        [sys.executable, '-c', code], capture_output=True, text=True,
        encoding='utf-8', errors='replace', timeout=60,
    )
    assert completed.returncode == 0, completed.stdout + completed.stderr
    assert 'Exception in Tkinter callback' not in completed.stderr
