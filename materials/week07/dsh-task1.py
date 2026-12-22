from deepseek_harness import DeepSeekHarness

with DeepSeekHarness(
    provider="deepseek-official",
    model="deepseek-v4-flash",          # 若报模型不存在，查官方文档/设置页的当前模型名
    profile="sdk-minimal",              # 官方教程的极简 profile：持久 pwsh + 完全访问（无沙箱），见下方"沙箱报错"说明
    max_tokens=49_152,
    cwd=r"C:\dsh-work\dsh-w7-task1",    # 一次性工作区（无沙箱兜底，此纪律是必需而非建议）
    dsh_home=r"C:\dsh-work\dsh-home-w7",  # 隔离的 harness 主目录
) as harness:
    result = harness.run(
        "读取工作区里独裁者游戏的结果 JSON，计算均值、标准差与频次分布，写一份统计摘要报告，然后运行它。",
        session_id="w7-task1-002",      # 独立任务用新 session id；若 sessions 根目录残留其他 profile 的旧会话产物（压缩方式不同），会报 compression 冲突——清理旧会话或换新 dsh_home
    )

print(result.final_response)