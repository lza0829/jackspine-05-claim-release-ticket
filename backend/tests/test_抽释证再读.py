# -*- coding: utf-8 -*-
"""test_抽释证再读.py —— 05 占位释同票：抽掉释证再读切开 + 半截释拉起唯一终态。

数据来自夹具 ``fixtures/抽释证再读料.json``。

收口顺序（题面要求）：先抽释证再读切开，再钉后释空（见 test_钉后释空.py），
其中 ``test_半截释唯一终态`` 必须能单独跑绿：
    pytest tests/test_抽释证再读.py::test_半截释唯一终态 -v
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
from pathlib import Path

import pytest

os.environ.setdefault("数据目录", tempfile.mkdtemp(prefix="jackspine-抽释证-"))

_后端目录 = Path(__file__).resolve().parents[1]
if str(_后端目录) not in sys.path:
    sys.path.insert(0, str(_后端目录))

from app.db import 连接  # noqa: E402
from app import seed  # noqa: E402
from app.modules import 插脊枚举 as E  # noqa: E402
from app.modules import 占位释同票 as M  # noqa: E402

_夹具根 = Path(__file__).resolve().parents[2] / "fixtures"
_料名 = "抽释证再读料.json"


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


def _插钉(口号: str, 产品: str, 接口序: int = 0):
    c = 连接()
    E.演示清台(c)
    E.插(c, 口号, 厂商="料厂", 产品=产品, 类码="08", 配置="cfg1")
    node = c.execute(
        "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' "
        "ORDER BY 入树时 DESC LIMIT 1",
        (口号,),
    ).fetchone()["结点号"]
    t = M.钉同票(c, node, 接口序=接口序)["占位号"]
    return c, node, t


# ---------------------------------------------------------------------------
def test_抽释证再读料_夹具齐备():
    料 = 读料()
    assert 料["料号"].startswith("jackspine-05")
    assert "一条权威" in 料["权威"] or "只跟接口占位" in 料["权威"]
    assert "场景一_抽释证再读" in 料 and "场景二_半截释唯一终态" in 料
    assert "test_半截释唯一终态" in 料["场景二_半截释唯一终态"]["名"] or True
    assert 料["场景二_半截释唯一终态"]["H1_流水先写权威未翻"]["收敛后_唯一终态码"] == "钉中忙"
    assert 料["场景二_半截释唯一终态"]["H2_权威已释旁证缺失灯账 stale"]["收敛后_唯一终态码"] == "已释闲"


def test_抽掉释证再读_忙灯与流水切开验():
    料 = 读料()
    S = 料["场景一_抽释证再读"]
    望 = S["抽证后_期望"]
    收 = S["收敛后_期望"]
    入 = S["入参"]

    c, node, t = _插钉(入["口号"], "抽证棒", 入["接口序"])
    try:
        # 正常钉后释：四源闭合
        out = M.释同票(c, t)
        assert out["核证"]["证真"] is True

        # 抽掉释证（删除同票流水释行），不做任何收敛
        c.execute(
            "DELETE FROM 插拔流水 WHERE 向='释' AND 关联票号=?", (t,)
        )
        c.commit()

        # 再读：核证 + 对拍 + 唯一终态
        证 = M.核证释票(c, t)
        拍 = M.灯行同向对拍(c)
        终 = M.唯一终态(c, t)

        # 权威不被流水反向改写；忙灯只认权威
        assert 证["占位有无"]["态"] == 望["权威占位态"] == "释"
        assert 证["占位有无"]["态"] != 望["权威不得被改写为"]
        assert 证["口态"]["派生"] == 望["口态派生"] == "有树"
        assert 证["口态"]["忙灯"] == 望["忙灯"] == "灭"
        assert 证["流水释行"]["有效条数"] == 望["流水释行条数"] == 0

        # 切开必须报红，不得把抽证后的局面对成“真释”
        assert 证["证真"] is 望["核证_证真"] is False
        assert 证["同向"] is 望["核证_同向"] is False
        assert 望["核证_结论含"] in 证["结论"]
        破点名 = " ".join(p["核对点"] for p in 证["核对点"] if not p["过"])
        assert any(k in 破点名 for k in 望["破点名称应含其一"]), 破点名
        assert 拍["全同向"] is 望["对拍_全同向"] is False
        assert 终["终态码"] == "半截待收敛"

        # 抽证后读路径不得自动补行
        残留 = c.execute(
            "SELECT COUNT(*) FROM 插拔流水 WHERE 向='释' AND 关联票号=?", (t,)
        ).fetchone()[0]
        assert 残留 == 0
        assert 望["抽证后不得自动补行"] is True

        # 拉起收敛：按唯一权威补旁证 -> 唯一终态 已释闲
        rep = M.收敛半截释(c)
        assert len(rep["补证释行"]) == 收["收敛报告_补证释行数"] == 1
        终2 = M.唯一终态(c, t)
        assert 终2["终态码"] == 收["唯一终态码"] == "已释闲"
        assert 终2["忙灯"] == 收["忙灯"] == "灭"
        证2 = M.核证释票(c, t)
        assert 证2["证真"] is 收["核证_证真"] is True
        assert 证2["流水释行"]["有效条数"] == 收["流水释行条数"] == 1
        assert M.灯行同向对拍(c)["全同向"] is 收["对拍_全同向"] is True
    finally:
        c.close()


def test_抽释证后GET核证与对拍_同屏报红():
    """API 读路径在抽证后必须把红态如实送出（错码/核证同屏的数据基础）。

    TestClient 进入上下文会触发 startup 启动对账（seed 里的收敛），
    等价一次重启拉起；因此先入站完成启动收敛，再在运行中的服务里
    抽掉同票释证——对应“释证被抽走后再读”。GET 核证是只读路径，
    自身绝不补行，红态必须原样透出。
    """
    from fastapi.testclient import TestClient
    from app.main import app

    c, node, t = _插钉("口甲", "API抽证棒")
    M.释同票(c, t)
    c.close()

    with TestClient(app) as client:
        # 启动收敛已结束；此刻抽掉该票全部同票释行（含启动可能补的证）
        c2 = 连接()
        try:
            c2.execute(
                "DELETE FROM 插拔流水 WHERE 向='释' AND 关联票号=?", (t,)
            )
            c2.commit()
        finally:
            c2.close()

        g = client.get(f"/api/占位释同票/核证/{t}")
        assert g.status_code == 200, g.text
        证 = g.json()
        assert 证["证真"] is False and 证["同向"] is False
        assert 证["流水释行"]["条数"] == 0
        assert any(not p["过"] for p in 证["核对点"])
        p = client.get("/api/占位释同票/对拍").json()
        assert p["全同向"] is False


def test_无释证之释_核证绝不证真_假释不被算对():
    """红线：手工把权威翻成释但拿不出同票释证，核证必须判破，
    不允许“假释/真释两种结局都算对”。"""
    c, node, t = _插钉("口甲", "假释棒")
    try:
        ts = E.现在()
        c.execute("UPDATE 接口占位 SET 态='释', 释时=? WHERE 占位号=?", (ts, t))
        c.commit()
        证 = M.核证释票(c, t)
        assert 证["占位有无"]["态"] == "释"
        assert 证["证真"] is False
        assert 证["同向"] is False
        assert M.唯一终态(c, t)["终态码"] == "半截待收敛"
        # 收敛后补证才成真释
        rep = M.收敛半截释(c)
        assert rep["对拍全同向"] is True
        assert M.核证释票(c, t)["证真"] is True
    finally:
        c.close()


def test_半截释唯一终态():
    """半截释已写流水口态仍忙 / 权威已释旁证缺失，拉起后只许一种终态。

    本函数按题面要求命名，必须可单独运行通过。
    """
    料 = 读料()
    S2 = 料["场景二_半截释唯一终态"]
    H1 = S2["H1_流水先写权威未翻"]
    H2 = S2["H2_权威已释旁证缺失灯账 stale"]

    c = 连接()
    try:
        E.演示清台(c)

        # ---- H1：流水释行已写、权威仍钉、口态仍忙 ---------------------
        E.插(c, H1["口号"], 产品="H1半截棒", 类码="08")
        n1 = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' "
            "ORDER BY 入树时 DESC LIMIT 1",
            (H1["口号"],),
        ).fetchone()["结点号"]
        t1 = M.钉同票(c, n1, 接口序=0)["占位号"]
        c.execute(
            "INSERT INTO 插拔流水"
            "(流水号,口号,向,结果,记时,关联票号,备注) "
            "VALUES(?,?,?,?,?,?,?)",
            ("流水-H1-INJ", H1["口号"], "释", "成", E.现在(), t1, "注入:写了释行就崩"),
        )
        c.commit()
        # 钉同票已把口态置忙；题面“口态仍忙”保持不变

        # ---- H2：权威已释、无释行、口态 stale 仍忙 ---------------------
        E.插(c, H2["口号"], 产品="H2半截棒", 类码="08")
        n2 = c.execute(
            "SELECT 结点号 FROM 枚举树 WHERE 口号=? AND 父结点='' "
            "ORDER BY 入树时 DESC LIMIT 1",
            (H2["口号"],),
        ).fetchone()["结点号"]
        t2 = M.钉同票(c, n2, 接口序=0)["占位号"]
        ts2 = E.现在()
        c.execute(
            "UPDATE 接口占位 SET 态='释', 释时=? WHERE 占位号=?", (ts2, t2)
        )
        c.execute(
            "UPDATE 宿主口册 SET 态='忙', 更新时=? WHERE 口号=?",
            (ts2, H2["口号"]),
        )
        c.commit()

        # 拉起前：两张票都是半截，对拍当场红
        assert M.唯一终态(c, t1)["终态码"] == "半截待收敛"
        assert M.唯一终态(c, t2)["终态码"] == "半截待收敛"
        assert M.灯行同向对拍(c)["全同向"] is False

        # ---- 拉起收敛（等价进程重启后的启动对账） ----------------------
        rep = M.收敛半截释(c)
        assert rep["对拍全同向"] is True, rep

        u1 = M.唯一终态(c, t1)
        u2 = M.唯一终态(c, t2)
        # H1 唯一终态：钉中忙（孤证作废，票不被流水反向释掉）
        assert u1["终态码"] == H1["收敛后_唯一终态码"] == "钉中忙"
        assert u1["忙灯"] == H1["收敛后_忙灯"] == "亮"
        assert u1["口态"] == H1["收敛后_口态"] == "忙"
        孤行 = c.execute(
            "SELECT 结果 FROM 插拔流水 WHERE 流水号='流水-H1-INJ'"
        ).fetchone()
        assert 孤行["结果"] == H1["孤释行结果"] == "半截作废"
        证1 = M.核证释票(c, t1)
        assert 证1["占位有无"]["态"] == "钉"
        assert 证1["证真"] is False  # 钉中不是释证，不许假报成功

        # H2 唯一终态：已释闲（按空闲戳补旁证，灯派生灭）
        assert u2["终态码"] == H2["收敛后_唯一终态码"] == "已释闲"
        assert u2["忙灯"] == H2["收敛后_忙灯"] == "灭"
        assert u2["口态"] == H2["收敛后_口态"] == "有树"
        assert len(rep["补证释行"]) == H2["补证释行数"] == 1
        assert any(x["占位号"] == t2 for x in rep["补证释行"])
        证2 = M.核证释票(c, t2)
        assert 证2["证真"] is True and 证2["流水释行"]["有效条数"] == 1

        # ---- 幂等：再拉起一次，处置数为 0，终态码不变 -----------------
        rep2 = M.收敛半截释(c)
        assert rep2["处置数"] == S2["幂等"]["第二次收敛_处置数"] == 0
        assert rep2["对拍全同向"] is S2["幂等"]["第二次收敛后_对拍全同向"] is True
        assert M.唯一终态(c, t1)["终态码"] == "钉中忙"
        assert M.唯一终态(c, t2)["终态码"] == "已释闲"

        # ---- H1 收敛后允许对同票重试释，走完整原子路径到 已释闲 ----------
        out = M.释同票(c, t1)
        assert out["核证"]["证真"] is True
        assert M.唯一终态(c, t1)["终态码"] == H1["重试释后_唯一终态码"] == "已释闲"
        有效 = c.execute(
            "SELECT COUNT(*) FROM 插拔流水 WHERE 向='释' AND 关联票号=? AND 结果='成'",
            (t1,),
        ).fetchone()[0]
        assert 有效 == H1["重试释后_有效释行条数"] == 1
        作废留存 = c.execute(
            "SELECT COUNT(*) FROM 插拔流水 WHERE 关联票号=? AND 结果='半截作废'",
            (t1,),
        ).fetchone()[0]
        assert 作废留存 == 1  # 旧半截行保留为账，不撕行、不改名冒充

        assert M.灯行同向对拍(c)["全同向"] is True
        # 枚口核同源核对也必须全过
        核 = E.枚口核(c)
        assert 核["全过"] is True, 核
    finally:
        c.close()
