# 抖音视频多 Agent 流水线 · 使用说明

用 CrewAI 把"做一条抖音视频"拆成流水线，4 个 Agent 接力完成：

```
调研员 → 编剧 → 合规审核员 → 分镜师
（搜要点）（写脚本）（挑风险）   （拆成拍摄清单）
```

所有 Agent 都通过你的 **New API** 调 **Gemini**，消耗你的 **$300 谷歌赠金**，形成完美闭环。

---

## 一、先准备环境

需要 Python 3.10+。建议用虚拟环境：

```bash
cd douyin_crew

# 建虚拟环境
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 装依赖
pip install -r requirements.txt
```

---

## 二、配置你的 New API

把 `.env.example` 复制成 `.env`，填入你自己的值：

```bash
cp .env.example .env
```

编辑 `.env`：

```
NEW_API_BASE=https://你的newapi域名/v1
NEW_API_KEY=sk-你的newapi令牌
```

> ⚠️ 两个关键点：
> 1. `NEW_API_BASE` 末尾要带 `/v1`，因为走的是 OpenAI 兼容端点（`/v1/chat/completions`）——这条路你之前已经实测可用。
> 2. `NEW_API_KEY` 填的是 **New API 自己生成的令牌**，不是 Google 的 JSON，也不是 Gemini 的 key。

然后让程序加载 `.env`（在 `crew_pipeline.py` 顶部已留好接口，或手动 export）：

```bash
export NEW_API_BASE=https://你的newapi域名/v1
export NEW_API_KEY=sk-你的newapi令牌
```

---

## 三、确认模型名

打开 `crew_pipeline.py`，确认这两行的模型名和你 New API 渠道里映射的一致：

```python
MODEL_CHEAP = "gemini-3.1-flash-lite"   # 调研用，便宜
MODEL_SMART = "gemini-3.5-flash"        # 写脚本用，质量好
```

如果你的 New API 渠道里没有这两个模型，先去后台"获取模型列表"加上，或改成你已有的模型名（比如 `gemini-2.5-pro`）。

---

## 四、运行

```bash
# 用默认主题
python crew_pipeline.py

# 或自定义主题
python crew_pipeline.py "做一条教人用AI写周报的抖音视频"
```

运行时会看到每个 Agent 依次工作：调研员先搜要点 → 编剧写脚本 → 审核员挑问题 → 分镜师出最终拍摄清单。最后打印出可直接用于剪映的分镜表。

---

## 五、流水线怎么工作的

```
你输入主题
   │
   ▼
┌─────────────┐
│ 调研员       │  输出：核心要点清单（步骤/门槛/误区/风险）
└──────┬──────┘
       ▼
┌─────────────┐
│ 编剧         │  输出：80-90秒脚本（时间轴+画面+口播）
└──────┬──────┘
       ▼
┌─────────────┐
│ 合规审核员    │  输出：审核报告（通过/需修改+建议）
└──────┬──────┘
       ▼
┌─────────────┐
│ 分镜师       │  输出：逐镜头拍摄清单（可导入剪映）
└─────────────┘
       │
       ▼
   最终交付物
```

每个 Agent 的输出会通过 `context` 传给下一个，形成接力。

---

## 六、省钱技巧

代码里已经做了**分级用模型**：调研这种简单活用便宜的 `flash-lite`，写脚本/审核这种要质量的用 `3.5-flash`。这样比全程用贵模型能省不少赠金。

如果想更省，可以把审核也换成 `flash-lite`。想要更高质量，把编剧换成 `gemini-3.1-pro`。

---

## 七、怎么扩展（进阶）

### 加"调研 Agent 真的能上网搜"

默认调研员只用模型自己的知识。要让它真联网搜最新政策，给它加搜索工具：

```python
from crewai_tools import SerperDevTool   # 需要 Serper API key
search_tool = SerperDevTool()

researcher = Agent(
    ...,
    tools=[search_tool],   # 加上工具
)
```

### 加"配音 Agent"

文字流水线跑通后，可以接 TTS（火山引擎/剪映语音合成 API）把口播文案转成语音文件。新增一个 Agent，任务是"调用 TTS 接口，把每段配音文案转成 mp3"。

### 改成并行/分支

把 `Process.sequential` 改成更复杂的流程，比如让"调研"和"竞品分析"两个 Agent 并行，再汇总给编剧。

---

## 八、现实提醒

- **文字环节（调研/脚本/分镜/审核）可以全自动**，这套代码就能搞定。
- **视频环节（录屏/剪辑）目前难全自动**。你这类教程的核心是真实的网页操作录屏，AI 编不出准确界面。所以最佳实践是：**这套流水线产出脚本+分镜+配音文案，你拿着去录屏 + 剪映成片。**
- 别追求"一键出片"，那会让你卡在做不到的环节。让 Agent 干它擅长的文字活，把省下的时间花在录屏和剪辑上。

---

## 九、文件说明

| 文件 | 作用 |
|------|------|
| `crew_pipeline.py` | 主程序，4 个 Agent + 任务编排 |
| `.env.example` | 环境变量模板，复制成 `.env` 填写 |
| `requirements.txt` | 依赖清单 |
| `README.md` | 本说明 |
