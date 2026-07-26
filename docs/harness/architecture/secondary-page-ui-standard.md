# Liora Secondary Page UI Standard

## Standard Contract

所有 Activity 二级页统一采用任务详情页的顶部结构：

1. 根布局处理系统 Window Insets，内容不得以固定绝对值假设状态栏高度。
2. 状态栏底部到页面工具栏顶部保留 `18dp`；横向页面边距为 `24dp`。
3. 工具栏高度 `56dp`，结构固定为 `48dp back + weighted centered title + 48dp spacer/action`。
4. 返回控件统一使用任务详情页同款短箭头 `‹`。左侧 `48dp × 48dp` 触控区从页面内容起点开始，箭头图形在触控区内使用 `start|center_vertical`，使图形左边缘与正文左边缘严格对齐；不得在触控区中水平居中，也不得使用长箭头 `←` 或普通“返回”文本代替。
5. 标题为 `22sp`、bold、单行居中，颜色使用 `hub_ink` 或 Feature 等价 Design Token。
6. 工具栏到首个正文块的标准间距为 `24dp`；同级页面不得自行创建另一套顶部数值。

## Reference

`activity_task_detail.xml` 是现有参考实现。新增页面应复用同一语义 Token；模块隔离时复制 Token 值必须保留相同资源名和本规范引用，后续建立 Design System Module 时统一迁移。
