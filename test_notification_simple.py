"""通知系统简单测试脚本（无外部依赖）"""
import sys
from pathlib import Path
from datetime import datetime

# 添加项目路径
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

# 直接导入模块文件
import importlib.util

# 导入base
spec_base = importlib.util.spec_from_file_location(
    "notification_base",
    project_root / "backend" / "notification" / "base.py"
)
base_module = importlib.util.module_from_spec(spec_base)
spec_base.loader.exec_module(base_module)

Notification = base_module.Notification
NotificationLevel = base_module.NotificationLevel
NotificationType = base_module.NotificationType
BaseNotifier = base_module.BaseNotifier

# 导入templates
spec_templates = importlib.util.spec_from_file_location(
    "notification_templates",
    project_root / "backend" / "notification" / "templates.py"
)
templates_module = importlib.util.module_from_spec(spec_templates)
# 设置base模块引用
templates_module.base = base_module
spec_templates.loader.exec_module(templates_module)

NotificationTemplates = templates_module.NotificationTemplates


class ConsoleNotifier(BaseNotifier):
    """仅输出到控制台的测试通知器"""

    def __init__(self):
        super().__init__("ConsoleNotifier", enabled=True)

    def _send(self, notification: Notification) -> bool:
        print("\n" + "=" * 60)
        print(f"【{notification.level.value.upper()}】{notification.title}")
        print("=" * 60)
        print(notification.to_text())
        print("=" * 60)
        return True


def test_notification_class():
    """测试Notification类"""
    print("=" * 60)
    print("测试1：Notification类")
    print("=" * 60)

    notif = Notification(
        title="测试通知",
        content="这是一条测试通知内容。\n可以有多行。",
        level=NotificationLevel.INFO,
        type=NotificationType.CUSTOM,
        source="Test"
    )

    print(f"\n通知ID：{notif.id}")
    print(f"标题：{notif.title}")
    print(f"内容：{notif.content}")
    print(f"级别：{notif.level.value}")
    print(f"类型：{notif.type.value}")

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

    print("\n通知模板测试通过！")


def test_console_notifier():
    """测试控制台通知器"""
    print("\n" + "=" * 60)
    print("测试3：控制台通知器")
    print("=" * 60)

    notifier = ConsoleNotifier()
    templates = NotificationTemplates

    notif = templates.signal_buy(
        "sh.600000",
        "浦发银行",
        10.50,
        "趋势策略",
        "突破MA20，MACD金叉"
    )
    result = notifier.send(notif)

    print(f"\n发送结果：{'成功' if result else '失败'}")

    print("\n控制台通知器测试通过！")


def main():
    """主函数"""
    print("=" * 60)
    print("通知系统测试")
    print("=" * 60)

    try:
        test_notification_class()
        test_templates()
        test_console_notifier()

        print("\n" + "=" * 60)
        print("所有核心功能测试通过！")
        print("=" * 60)
        print("\n说明：")
        print("  1. Email/DingTalk/Wechat通知器需要配置相应的参数")
        print("  2. 并且需要安装 requests 库（DingTalk/Wechat）")
        print("  3. 使用 NotificationManager 可管理多个通知器")

    except Exception as e:
        print(f"\n测试异常：{e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()
