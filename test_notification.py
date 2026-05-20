"""通知系统测试脚本"""
import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from backend.notification import (
    Notification,
    NotificationLevel,
    NotificationType,
    EmailNotifier,
    DingTalkNotifier,
    WechatNotifier,
    NotificationManager,
    NotificationTemplates
)


def test_notification_class():
    """测试Notification类"""
    print("=" * 60)
    print("测试1：Notification类")
    print("=" * 60)

    # 创建通知
    notif = Notification(
        title="测试通知",
        content="这是一条测试通知内容。\n可以有多行。",
        level=NotificationLevel.INFO,
        type=NotificationType.CUSTOM,
        source="Test"
    )

    print(f"通知ID：{notif.id}")
    print(f"标题：{notif.title}")
    print(f"内容：{notif.content}")
    print(f"级别：{notif.level.value}")
    print(f"类型：{notif.type.value}")

    print("\n文本格式：")
    print(notif.to_text())

    print("\nMarkdown格式：")
    print(notif.to_markdown())

    print("\nJSON格式：")
    print(notif.to_json())

    print("\nNotification类测试通过！")


def test_templates():
    """测试通知模板"""
    print("\n" + "=" * 60)
    print("测试2：通知模板")
    print("=" * 60)

    templates = NotificationTemplates

    print("\n1. 买入信号模板：")
    buy_notif = templates.signal_buy(
        "sh.600000",
        "浦发银行",
        10.50,
        "趋势策略",
        "突破MA20，MACD金叉"
    )
    print(buy_notif.to_text())

    print("\n2. 卖出信号模板：")
    sell_notif = templates.signal_sell(
        "sh.600000",
        "浦发银行",
        11.20,
        "趋势策略",
        "跌破MA20，MACD死叉",
        0.0667
    )
    print(sell_notif.to_text())

    print("\n3. 订单成交通知：")
    order_notif = templates.order_traded(
        "sh.600000",
        "浦发银行",
        "买入",
        1000,
        10.50,
        10500.00
    )
    print(order_notif.to_text())

    print("\n4. 风险预警通知：")
    risk_notif = templates.risk_warning(
        "sh.600000",
        "浦发银行",
        "止损触发",
        "价格跌破止损线",
        9.80
    )
    print(risk_notif.to_text())

    print("\n5. 日报通知：")
    daily_notif = templates.daily_report(
        total_pnl=5000.00,
        pnl_pct=0.05,
        total_value=105000.00,
        trade_count=3,
        position_count=5
    )
    print(daily_notif.to_text())

    print("\n通知模板测试通过！")


def test_manager():
    """测试通知管理器"""
    print("\n" + "=" * 60)
    print("测试3：通知管理器")
    print("=" * 60)

    manager = NotificationManager()

    # 测试添加通知到历史
    print("\n添加通知到历史记录...")

    for i in range(5):
        notif = Notification(
            title=f"测试通知 {i+1}",
            content=f"这是第 {i+1} 条测试通知",
            level=NotificationLevel.INFO,
            source="Test"
        )
        manager._add_to_history(notif)

    print(f"历史记录数量：{len(manager.history)}")

    # 获取历史
    print("\n获取最近3条历史：")
    history = manager.get_history(limit=3)
    for notif in history:
        print(f"  - {notif.title}")

    print("\n通知管理器测试通过！")


def main():
    """主函数"""
    print("=" * 60)
    print("通知系统测试")
    print("=" * 60)

    try:
        # 运行测试
        test_notification_class()
        test_templates()
        test_manager()

        print("\n" + "=" * 60)
        print("所有核心功能测试通过！")
        print("=" * 60)
        print("\n说明：")
        print("  若要测试实际发送通知功能，")
        print("  请配置相应的通知器（Email/DingTalk/Wechat）。")

    except Exception as e:
        print(f"\n测试异常：{e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
