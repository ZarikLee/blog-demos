"""表映射维护脚本（辅助工具）

负责同步新旧表结构的映射关系。
注意：本脚本需要人工在迁移前手动执行，执行器不会调用它。
"""
MAPPINGS = {
    "old_account": "new_account",
    "old_position": "new_position",
}
