import os
import time
import logging
import requests

logger = logging.getLogger(__name__)


class FinancialCultureSolver:
    """
    وحدة تشغيل وحل فصول الثقافة المالية باستخدام جلسة الطالب.
    يمكن ضبط روابط أو نقاط النهاية عبر متغيرات البيئة دون تعديل الكود الأساسي.
    """

    def __init__(self, student_code: str, password: str, timeout: int = 20):
        self.student_code = student_code.strip()
        self.password = password.strip()
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/124.0.0.0 Safari/537.36"
            ),
            "Accept": "application/json, text/html, */*",
        })

        # إعدادات قابلة للتعديل عبر Environment Variables في Railway عند الحاجة
        self.login_url = os.getenv("CULTURE_LOGIN_URL", "").strip()
        self.chapters_url = os.getenv("CULTURE_CHAPTERS_URL", "").strip()
        self.solve_url = os.getenv("CULTURE_SOLVE_URL", "").strip()
        self.step_delay = float(os.getenv("CULTURE_STEP_DELAY", "1.0"))

    def authenticate(self) -> tuple[bool, str]:
        """محاولة تأكيد أو فتح جلسة الطالب."""
        if not self.student_code or not self.password:
            return False, "بيانات الطالب غير مكتملة (كود الطالب أو كلمة المرور فارغة)."

        if not self.login_url:
            # في حال كانت الجلسة مجهزة مسبقاً عبر الكود الأساسي
            return True, "تم اعتماد جلسة الطالب الحالية."

        try:
            resp = self.session.post(
                self.login_url,
                json={"student_code": self.student_code, "password": self.password},
                timeout=self.timeout,
            )
            if resp.status_code in (200, 201):
                return True, "تم تسجيل الدخول بنجاح على منصة الثقافة المالية."
            return False, f"تعذر تسجيل الدخول على المنصة (رمز الحالة: {resp.status_code})."
        except requests.RequestException as exc:
            logger.exception("خطأ أثناء محاولة الدخول لمنصة الثقافة المالية")
            return False, f"حدث خطأ في الاتصال أثناء تسجيل الدخول: {exc}"

    def fetch_chapters(self) -> tuple[bool, list[dict] | str]:
        """جلب قائمة فصول الثقافة المالية."""
        if not self.chapters_url:
            return False, (
                "لم يتم ضبط رابط/مسار فصول الثقافة المالية بعد "
                "(CULTURE_CHAPTERS_URL غير محدد)."
            )

        try:
            resp = self.session.get(self.chapters_url, timeout=self.timeout)
            resp.raise_for_status()
            data = resp.json()

            if isinstance(data, list):
                return True, data
            if isinstance(data, dict):
                for key in ("chapters", "modules", "units", "data", "items"):
                    if isinstance(data.get(key), list):
                        return True, data[key]
            return False, "تم استلام استجابة غير متوقعة عند قراءة قائمة الفصول."
        except Exception as exc:
            logger.exception("خطأ أثناء جلب فصول الثقافة المالية")
            return False, f"تعذر قراءة الفصول من المنصة: {exc}"

    def solve_chapter(self, chapter: dict, index: int) -> tuple[bool, str]:
        """تنفيذ أو إرسال حل فصل واحد."""
        chapter_id = chapter.get("id") or chapter.get("chapter_id") or chapter.get("code") or index
        chapter_title = (
            chapter.get("title")
            or chapter.get("name")
            or chapter.get("chapter_name")
            or f"الفصل {index}"
        )

        if not self.solve_url:
            return False, f"{chapter_title}: لم يتم ضبط مسار الإرسال/الحل (CULTURE_SOLVE_URL)."

        try:
            resp = self.session.post(
                self.solve_url,
                json={
                    "student_code": self.student_code,
                    "chapter_id": chapter_id,
                    "chapter": chapter,
                },
                timeout=self.timeout,
            )
            if resp.status_code in (200, 201, 202):
                return True, f"تم إنهاء {chapter_title} بنجاح."
            return False, f"تعذر إتمام {chapter_title} (رمز الحالة: {resp.status_code})."
        except requests.RequestException as exc:
            logger.exception("خطأ أثناء حل الفصل %s", chapter_title)
            return False, f"حدث خطأ في الاتصال أثناء حل {chapter_title}: {exc}"

    def run_all_chapters(self, on_progress=None) -> str:
        """
        تشغيل دورة حل الفصول كاملة وإرجاع تقرير نهائي نصي.
        on_progress: دالة اختيارية تستقبل رسالة نصية لإرسالها للمستخدم لحظياً.
        """
        def notify(msg: str):
            logger.info(msg)
            if callable(on_progress):
                try:
                    on_progress(msg)
                except Exception:
                    logger.warning("تعذر إرسال تحديث التقدم: %s", msg)

        ok_auth, auth_msg = self.authenticate()
        notify(auth_msg)
        if not ok_auth:
            return f"❌ توقف التشغيل: {auth_msg}"

        ok_chapters, chapters_or_err = self.fetch_chapters()
        if not ok_chapters:
            msg = (
                "⚠️ تم تجهيز الجلسة، لكن لم يتم ربط مسارات منصة الثقافة المالية الفعلية بعد.\n"
                f"السبب: {chapters_or_err}\n\n"
                "بمجرد إضافة روابط/نقاط نهاية المنصة أو شكل طلباتها، سيكمل البوت الفصول تلقائياً."
            )
            notify(msg)
            return msg

        chapters = chapters_or_err
        if not chapters:
            msg = "ℹ️ لم يتم العثور على فصول متاحة للحل في الحساب حالياً."
            notify(msg)
            return msg

        completed = 0
        failed = 0
        report_lines = [f"📊 تقرير حل فصول الثقافة المالية (الإجمالي: {len(chapters)}):"]

        for idx, chapter in enumerate(chapters, start=1):
            ok_solve, detail = self.solve_chapter(chapter, idx)
            if ok_solve:
                completed += 1
                line = f"✅ [{idx}/{len(chapters)}] {detail}"
            else:
                failed += 1
                line = f"⚠️ [{idx}/{len(chapters)}] {detail}"

            report_lines.append(line)
            notify(line)

            if self.step_delay > 0 and idx < len(chapters):
                time.sleep(self.step_delay)

        summary = (
            f"\nالنتيجة النهائية: تم إنجاز {completed} فصل، وتعذر إتمام {failed} فصل."
        )
        final_report = "\n".join(report_lines) + summary
        return final_report
