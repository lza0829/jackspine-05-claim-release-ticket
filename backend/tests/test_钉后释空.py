# -*- coding: utf-8 -*-
"""test_钉后释空.py —— 05 占位释同票：钉后点释必须同票、同终态、可核证。

数据来自夹具 ``fixtures/钉后释空料.json``；覆盖：
  * seed 口甲钉中一行；
  * 钉后释空：释写 + GET 核证释票四字段同源（占位有无/流水释行/口态/核对点）；
  * 连点释错码 ``释票-已结`` 且不双写（串行连点不冒充双线程）；
  * 邻口释票越口被拒、本口占位不被串消；
  * 枚口核/对拍同源；
  * ``钉释交错对撞.py`` 真双线程子进程对撞通过；
  * 进程内真双线程钉释同窗对撞。
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

import pytest

# 独立临时数据目录（单独运行本文件时先生效；全量运行时复用 app.db 已绑定路径，
# 由 _fresh_db 夹具按 dbmod.库路径 清库重建）。
os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="jackspine-钉后释空-"))

_后端目录 = Path(__file__).resolve().parents[1]
if str(_后端目录) not in sys.path:
    sys.path.insert(0, str(_后端目录))

from app.db import 连接  # noqa: E402
from app import seed  # noqa: E402
from app.modules import 插脊枚举 as E  # noqa: E402
from app.modules import 占位释同票 as M  # noqa: E402

from fastapi.testclient import TestClient  # noqa: E402
from app.main import app  # noqa: E402

_夹具根 = Path(__file__).resolve().parents[2] / "fixtures"
_料名 = "钉后释空料.json"


def 读料() -> dict:
    p = _夹具根 / _料名
    if not p.exists():
        p = Path(os.environ.get("预置目录", _夹具根)) / _料名
    with p.open(encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(autouse=True)
def _fresh_db():
    import app.db as dbmod

    dbp = Path(dbmod.库路径)
    for q in (dbp, Path(str(dbp) + "-wal"), Path(str(dbp) + "-shm")):
        if q.exists():
            q.unlink()
    seed.初始化库()
    yield


def _清台插钉(口号: str, 产品: str = "料棒", 接口序: int = 0, 厂商: str = "料厂"):
    """清台 -> 插棒长树 -> 钉票，返回 (连接, 结点号, 占位号)。调用方负责关闭连接。"""
    c = 连接()
    E.演示清台(c)
    E.插(c, 口号, 厂商=厂商, 产品=产品, 类码="08", 配置="cfg1")
    node = c.execute(
        "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' "
        "ORDER BY 入树时 DESC LIMIT 1",
        (口号,),
    ).fetchone()["结点号"]
    t = M.钉同票(c, node, 接口序=接口序)["占位号"]
    return c, node, t


# ---------------------------------------------------------------------------
def test_钉后释空料_夹具齐备且权威声明唯一():
    料 = 读料()
    assert 料["料号"].startswith("jackspine-05")
    assert "接口占位" in 料["唯一权威"] and "旁证" in 料["唯一权威"]
    for k in ("主场景_钉后释空", "连点释", "邻口串释", "seed现场", "路径"):
        assert k in 料, f"夹具缺段：{k}"
    assert 料["路径"]["核证释票"].startswith("GET ")
    assert "核证/{占位号}" in 料["路径"]["核证释票"]


def test_seed_口甲钉中一行():
    c = 连接()
    try:
        钉行 = c.execute(
            "SELECT * FROM 接口占位 WHERE 口号='口甲' AND 态='钉'"
        ).fetchall()
        assert len(钉行) == 1, f"seed 必须口甲钉中一行，实际 {len(钉行)}"
        行 = dict(钉行[0])
        assert 行["接口序"] == 0
        口 = c.execute("SELECT 态 FROM 宿主口册 WHERE 口号='口甲'").fetchone()
        assert 口["态"] == "忙"
        终 = M.唯一终态(c, 行["占位号"])
        assert 终["终态码"] == "钉中忙"
        assert 终["忙灯"] == "亮"
        拍 = M.灯行同向对拍(c)
        assert 拍["全同向"] is True
    finally:
        c.close()


def test_钉后释空_模块同票核证_严格按料():
    料 = 读料()
    入 = 料["主场景_钉后释空"]["入参"]
    望 = 料["主场景_钉后释空"]["期望"]
    c, node, t = _清台插钉(
        入["口号"], 产品=入["产品"], 接口序=入["接口序"], 厂商=入["厂商"]
    )
    try:
        # 钉后状态
        钉证 = M.核证释票(c, t)
        assert 钉证["占位有无"]["态"] == 望["钉后_票态"]
        assert 钉证["口态"]["派生"] == 望["钉后_口态"]
        assert 钉证["口态"]["忙灯"] == 望["钉后_忙灯"]

        # 点释：模块释写（同事务权威翻转 + 释行旁证 + 灯派生 + 同事务核证）
        out = M.释同票(c, t)
        assert out["态"] == 望["释返回_态"]
        assert out["口态"] == 望["释返回_口态"]
        assert out["忙灯"] == 望["释返回_忙灯"]

        # GET 核证释票四源切开
        证 = M.核证释票(c, t)
        for k in 望["核证_顶层四键"]:
            assert k in 证, f"核证缺字段 {k}"
        assert 证["证真"] is 望["核证_证真"]
        assert 证["同向"] is 望["核证_同向"]
        assert 证["占位有无"]["态"] == 望["核证_占位态"]
        assert 证["流水释行"]["有效条数"] == 望["核证_流水释行条数"]
        assert 证["流水释行"]["关联票号"] == t
        assert 证["口态"]["派生"] == 望["核证_口态派生"]
        assert 证["口态"]["存储"] == 望["核证_口态存储"]
        assert 证["口态"]["忙灯"] == 望["核证_忙灯"]
        assert all(p["过"] for p in 证["核对点"]) is 望["核证_核对点全过"]

        拍 = M.灯行同向对拍(c)
        assert 拍["全同向"] is 望["对拍_全同向"]
        钉数 = c.execute(
            "SELECT COUNT(*) FROM 接口占位 WHERE 口号=? AND 态='钉'",
            (入["口号"],),
        ).fetchone()[0]
        assert 钉数 == 望["释后_口甲钉中计数"]
        释票行 = c.execute(
            "SELECT 态,释时 FROM 接口占位 WHERE 占位号=?", (t,)
        ).fetchone()
        assert 释票行["态"] == "释" and 释票行["释时"] != ""
        # 释行与释写回执同一条流水
        assert 证["流水释行"]["流水号"] == out["流水号"]
    finally:
        c.close()


def test_钉后释空_HTTP释写与GET核证分路径():
    料 = 读料()
    入 = 料["主场景_钉后释空"]["入参"]
    c, node, t = _清台插钉(入["口号"], 产品=入["产品"])
    c.close()
    with TestClient(app) as client:
        r = client.post(f"/api/占位释同票/释/{t}")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["态"] == "释"
        assert body["核证"]["证真"] is True
        # 释写与核证分路径：GET 独立核证
        g = client.get(f"/api/占位释同票/核证/{t}")
        assert g.status_code == 200, g.text
        证 = g.json()
        assert set(["占位有无", "流水释行", "口态", "核对点"]).issubset(证.keys())
        assert 证["证真"] is True
        assert 证["流水释行"]["条数"] == 1
        # 旧释占位入口也已接到同票模块（不允许旧路径只拨灯）
        c2, _, t2 = _清台插钉("口乙", 产品="旧路棒")
        c2.close()
        r2 = client.post(f"/api/释占位/{t2}")
        assert r2.status_code == 200, r2.text
        g2 = client.get(f"/api/占位释同票/核证/{t2}").json()
        assert g2["证真"] is True and g2["流水释行"]["条数"] == 1


def test_连点释_错码已结且不双写():
    料 = 读料()
    望 = 料["连点释"]
    c, _, t = _清台插钉("口甲", 产品="连点棒")
    c.close()
    with TestClient(app) as client:
        r1 = client.post(f"/api/占位释同票/释/{t}")
        assert r1.status_code == 200, r1.text
        r2 = client.post(f"/api/占位释同票/释/{t}")
        assert r2.status_code == 望["第二次释_期望HTTP"]
        detail = r2.json()["detail"]
        assert detail["错码"] == 望["第二次释_期望错码"]
        assert detail["核证"]["证真"] is True  # 错码与核证同体返回
        # 第三次（模块直调）同样走已结
        c3 = 连接()
        try:
            with pytest.raises(M.释票已结) as ei:
                M.释同票(c3, t)
            assert ei.value.错码 == 望["第二次释_期望错码"]
        finally:
            c3.close()
        c4 = 连接()
        try:
            n = c4.execute(
                "SELECT COUNT(*) FROM 插拔流水 WHERE 向='释' AND 关联票号=? AND 结果='成'",
                (t,),
            ).fetchone()[0]
            assert n == 望["连点后_有效释行条数"]
            assert c4.execute(
                "SELECT 态 FROM 接口占位 WHERE 占位号=?", (t,)
            ).fetchone()["态"] == 望["连点后_票态"]
        finally:
            c4.close()


def test_邻口串释_越口拒且本口占位不动():
    料 = 读料()
    望 = 料["邻口串释"]
    c = 连接()
    try:
        E.演示清台(c)
        E.插(c, 望["甲口"], 产品="甲棒邻")
        甲node = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号=? ORDER BY 入树时 DESC LIMIT 1",
            (望["甲口"],),
        ).fetchone()["结点号"]
        甲票 = M.钉同票(c, 甲node, 0)["占位号"]
        E.插(c, 望["乙口"], 产品="乙棒邻")
        乙node = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号=? ORDER BY 入树时 DESC LIMIT 1",
            (望["乙口"],),
        ).fetchone()["结点号"]
        乙票 = M.钉同票(c, 乙node, 0)["占位号"]
    finally:
        c.close()

    with TestClient(app) as client:
        # 以口甲名义释口乙的票 -> 邻口串消拒
        r = client.post(
            "/api/占位释同票/释口",
            json={"口号": 望["越口请求口号"], "占位号": 乙票},
        )
        assert r.status_code == 望["期望越口HTTP"], r.text
        assert r.json()["detail"]["错码"] == 望["期望越口错码"]
        # 越口失败后乙票仍钉
        g乙 = client.get(f"/api/占位释同票/核证/{乙票}").json()
        assert g乙["占位有无"]["态"] == "钉"
        # 正常按票号释乙
        r2 = client.post(f"/api/占位释同票/释/{乙票}")
        assert r2.status_code == 200, r2.text

    c = 连接()
    try:
        assert c.execute(
            "SELECT 态 FROM 接口占位 WHERE 占位号=?", (甲票,)
        ).fetchone()["态"] == 望["释乙后_甲票态"]
        assert c.execute(
            "SELECT 态 FROM 宿主口册 WHERE 口号=?", (望["甲口"],)
        ).fetchone()["态"] == 望["释乙后_甲口态"]
        甲证 = M.核证释票(c, 甲票)
        assert 甲证["占位有无"]["态"] == "钉"
        assert 甲证["口态"]["忙灯"] == 望["释乙后_甲忙灯"]
        assert 甲证["结论"].startswith("钉中")
        assert c.execute(
            "SELECT 态 FROM 接口占位 WHERE 占位号=?", (乙票,)
        ).fetchone()["态"] == 望["释乙后_乙票态"]
        assert c.execute(
            "SELECT 态 FROM 宿主口册 WHERE 口号=?", (望["乙口"],)
        ).fetchone()["态"] == 望["释乙后_乙口态"]
        拍 = M.灯行同向对拍(c)
        assert 拍["全同向"] is True
    finally:
        c.close()


def test_枚口核四字段同源():
    c, _, t = _清台插钉("口甲", 产品="核字段棒")
    c.close()
    with TestClient(app) as client:
        r = client.get("/api/枚口核")
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["全过"] is True
        甲行 = next(x for x in data["行"] if x["口号"] == "口甲")
        # 四字段同源：忙灯/派生口态/钉中/有效释行 + 灯账同向
        for k in ("口态", "派生口态", "忙灯", "钉中", "有效释行", "灯账同向", "核对"):
            assert k in 甲行, f"枚口核缺同源字段 {k}"
        assert 甲行["忙灯"] == "亮" and 甲行["灯账同向"] == "是" and 甲行["核对"] == "过"
        # 释后再核：灯灭、全过
        assert client.post(f"/api/占位释同票/释/{t}").status_code == 200
        data2 = client.get("/api/枚口核?口号=口甲").json()
        甲2 = data2["行"][0]
        assert 甲2["忙灯"] == "灭" and 甲2["钉中"] == 0
        assert 甲2["派生口态"] == "有树" and 甲2["核对"] == "过"
        拍 = client.get("/api/占位释同票/对拍").json()
        assert 拍["全同向"] is True


def test_钉释交错对撞脚本_真双线程子进程():
    脚本 = _后端目录 / "钉释交错对撞.py"
    assert 脚本.exists(), f"缺脚本 {脚本}"
    源 = 脚本.read_text(encoding="utf-8")
    assert "threading.Thread" in 源 and "Barrier" in 源, "脚本必须真双线程"
    proc = subprocess.run(
        [sys.executable, str(脚本), "12"],
        cwd=str(_后端目录),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=180,
        env={**os.environ, "PYTHONPATH": str(_后端目录)},
    )
    assert proc.returncode == 0, f"对撞脚本失败:\nSTDOUT={proc.stdout}\nSTDERR={proc.stderr}"
    assert "真实 threading.Thread" in proc.stdout
    assert "真双线程证据：[True]" in proc.stdout
    assert "结论: 通过" in proc.stdout
    assert "释票-已结" in proc.stdout and "释票-邻口串消" in proc.stdout


def test_钉释同窗_进程内真双线程只许一种终态():
    c, node, t = _清台插钉("口甲", 产品="内撞棒")
    c.close()
    barrier = threading.Barrier(2)
    账 = {}

    def 释工():
        cc = 连接()
        try:
            barrier.wait(timeout=15)
            try:
                r = M.释同票(cc, t)
                账["释"] = {"ok": True, "证真": r["核证"]["证真"]}
            except Exception as e:  # noqa: BLE001
                账["释"] = {"ok": False, "err": repr(e)}
        finally:
            cc.close()

    def 钉工():
        cc = 连接()
        try:
            barrier.wait(timeout=15)
            try:
                r = M.钉同票(cc, node, 接口序=0, 幂等键="内撞-同槽-0")
                账["钉"] = {"ok": True, "票": r["占位号"]}
            except M.释票异常 as e:
                账["钉"] = {"ok": False, "错码": e.错码}
        finally:
            cc.close()

    th1 = threading.Thread(target=释工, name="内-释")
    th2 = threading.Thread(target=钉工, name="内-钉")
    th1.start(); th2.start()
    th1.join(30); th2.join(30)
    assert not th1.is_alive() and not th2.is_alive()
    assert 账.get("释", {}).get("ok") is True and 账["释"]["证真"] is True
    assert 账.get("钉", {}).get("ok") is True or 账.get("钉", {}).get("错码") == "钉票-接口已钉"

    v = 连接()
    try:
        证 = M.核证释票(v, t)
        assert 证["占位有无"]["态"] == "释" and 证["证真"] is True
        assert 证["流水释行"]["有效条数"] == 1
        槽钉 = v.execute(
            "SELECT COUNT(*) FROM 接口占位 WHERE 结点号=? AND 接口序=0 AND 态='钉'",
            (node,),
        ).fetchone()[0]
        assert 槽钉 <= 1
        assert M.灯行同向对拍(v)["全同向"] is True
    finally:
        v.close()
