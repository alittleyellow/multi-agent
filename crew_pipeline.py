"""
抖音视频脚本多 Agent 流水线
===========================
用 CrewAI 把"做一条抖音视频"拆成流水线：
  调研 → 编剧 → 审核 → 分镜
所有 Agent 通过你的 New API 调 Gemini，消耗 $300 赠金。

用法：
    python crew_pipeline.py "做一条内地用户领取谷歌300美金赠金的抖音教程"
"""

import os
import sys
from crewai import Agent, Task, Crew, Process, LLM

# ============================================================
# 一、配置：接你的 New API + Gemini
# ============================================================
# 这三个值改成你自己的。也可以用环境变量传入（见 .env.example）。
NEW_API_BASE = os.getenv("NEW_API_BASE", "https://你的newapi域名/v1")
NEW_API_KEY  = os.getenv("NEW_API_KEY",  "sk-你的newapi令牌")

# 不同环节用不同模型省钱：
#   - 搜索/调研这种简单活 → 便宜的 flash-lite
#   - 写脚本/审核这种要质量 → 3.5 flash
# 模型名要和你 New API 渠道里映射的名字一致！
MODEL_CHEAP = "gemini-3.1-flash-lite"   # 便宜，干杂活
MODEL_SMART = "gemini-3.5-flash"        # 好一点，写脚本

def make_llm(model_name: str) -> LLM:
    """构造一个走 New API 的 LLM 实例。
    CrewAI 底层用 litellm，openai/ 前缀表示走 OpenAI 兼容端点
    （也就是你 New API 的 /v1/chat/completions，已验证可用）。
    """
    return LLM(
        model=f"openai/{model_name}",
        base_url=NEW_API_BASE,
        api_key=NEW_API_KEY,
        temperature=0.7,
    )

llm_cheap = make_llm(MODEL_CHEAP)
llm_smart = make_llm(MODEL_SMART)


# ============================================================
# 二、定义 4 个 Agent（每个就是一个"专家")
# ============================================================

# 1) 调研员 —— 负责搜集最新政策和事实核查
researcher = Agent(
    role="短视频选题调研员",
    goal="围绕给定主题，整理出准确、最新、可拍成视频的关键事实点和受众痛点",
    backstory=(
        "你是一名严谨的资料调研员，擅长把复杂主题拆成观众能听懂的要点。"
        "你只陈述可靠事实，对不确定的信息会标注'需核实'，绝不编造数据。"
    ),
    llm=llm_cheap,        # 调研用便宜模型
    verbose=True,
    allow_delegation=False,
)

# 2) 编剧 —— 负责写出有钩子、控制时长的脚本
writer = Agent(
    role="抖音爆款编剧",
    goal="根据调研要点，写出一条 80-90 秒、有强钩子、节奏紧凑的口播脚本",
    backstory=(
        "你深谙短视频完播率的秘密：3 秒内必须抓住人，开头先筛选目标观众，"
        "中间干货密集，结尾有明确引导。你的文案口语化、节奏快、不啰嗦。"
        "你会用【时间轴】【画面提示】【口播文案】的结构来组织脚本。"
    ),
    llm=llm_smart,
    verbose=True,
    allow_delegation=False,
)

# 3) 合规审核员 —— 负责挑出违规/翻车风险
reviewer = Agent(
    role="内容合规审核员",
    goal="审查脚本，找出任何可能导致平台限流、举报或误导观众的内容，给出修改意见",
    backstory=(
        "你熟悉短视频平台审核规则。你会特别警惕：教人钻规则空子、薅羊毛刷号、"
        "误导性承诺、夸大收益、敏感词。你的输出是一份'通过 / 需修改'的审核报告，"
        "若需修改，明确指出问题句子和改法。"
    ),
    llm=llm_smart,
    verbose=True,
    allow_delegation=False,
)

# 4) 分镜师 —— 把脚本拆成可执行的拍摄清单
storyboarder = Agent(
    role="分镜与制作清单设计师",
    goal="把最终脚本拆解成逐镜头的分镜表：画面内容、字幕、配音文案、素材来源",
    backstory=(
        "你把脚本翻译成制作团队能直接执行的清单。每个镜头标明：时长、画面提示"
        "（录屏/AI生成空镜/字幕卡）、屏幕字幕、配音文案。方便直接导入剪映制作。"
    ),
    llm=llm_smart,
    verbose=True,
    allow_delegation=False,
)


# ============================================================
# 三、定义任务（每个 Agent 干的具体活，按顺序串联）
# ============================================================

def build_tasks(topic: str):
    research_task = Task(
        description=(
            f"主题：{topic}\n"
            "整理这条视频需要的核心事实点（5-8 条），包括：关键步骤、观众最关心的"
            "门槛/限制、常见误区、需要提醒的风险。每条简短一句。"
        ),
        expected_output="一份带要点编号的调研清单，覆盖步骤、门槛、误区、风险。",
        agent=researcher,
    )

    write_task = Task(
        description=(
            "根据调研清单，写一条 80-90 秒抖音口播脚本。要求：\n"
            "1. 开头 3-4 秒强钩子；\n"
            "2. 紧接着先讲清楚资格/门槛，筛选目标观众；\n"
            "3. 主体分步骤，干货密集；\n"
            "4. 结尾有点赞关注引导；\n"
            "5. 用【时间轴｜画面提示｜口播文案】结构呈现。"
        ),
        expected_output="一份结构化的完整脚本，含时间轴、画面提示、口播文案。",
        agent=writer,
        context=[research_task],
    )

    review_task = Task(
        description=(
            "审查上面的脚本。检查是否有：教人刷号/钻空子、夸大收益、误导性承诺、"
            "敏感词、可能被举报或限流的表达。\n"
            "输出审核报告：先给'通过'或'需修改'结论；若需修改，逐条列出问题句子+建议改法。"
        ),
        expected_output="一份审核报告，含结论和具体修改建议。",
        agent=reviewer,
        context=[write_task],
    )

    storyboard_task = Task(
        description=(
            "结合脚本和审核意见（采纳修改建议），输出最终可执行的分镜表。\n"
            "每个镜头一行，包含：序号 | 时长 | 画面提示 | 屏幕字幕 | 配音文案。\n"
            "画面提示要标明是'录屏'、'AI生成空镜'还是'字幕卡'。"
        ),
        expected_output="一份逐镜头的分镜制作清单，可直接用于剪映制作。",
        agent=storyboarder,
        context=[write_task, review_task],
    )

    return [research_task, write_task, review_task, storyboard_task]


# ============================================================
# 四、组装 Crew 并运行
# ============================================================

def run(topic: str):
    crew = Crew(
        agents=[researcher, writer, reviewer, storyboarder],
        tasks=build_tasks(topic),
        process=Process.sequential,   # 按顺序流水线执行
        verbose=True,
    )
    result = crew.kickoff()
    return result


if __name__ == "__main__":
    topic = sys.argv[1] if len(sys.argv) > 1 else \
        "做一条内地用户领取谷歌300美金云赠金的抖音教程"
    print(f"\n{'='*60}\n开始制作：{topic}\n{'='*60}\n")
    output = run(topic)
    print(f"\n{'='*60}\n最终交付物（分镜表）\n{'='*60}\n")
    print(output)
