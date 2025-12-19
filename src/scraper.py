"""
SonarQube Background Tasks Scraper
Playwright를 사용하여 SonarQube Background Tasks 페이지의 로그를 수집합니다.
"""

import asyncio
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict
from playwright.async_api import async_playwright, Page, Browser, BrowserContext, Playwright, TimeoutError as PlaywrightTimeoutError, Error as PlaywrightError

from src.storage import StorageManager


# 상수 정의 (SonarQube 중복 리터럴 위반 해결)
class Selectors:
    """CSS 선택자 상수"""
    CALENDAR = '.DayPicker, .date-input-calendar, [class*="DayPicker"]'
    DAY_PICKER = '.DayPicker, [class*="DayPicker"]'
    TABLE_ROW = 'table tbody tr'
    POPUP_ARROW = '.popup-arrow'
    MENU = '[role="menu"]'
    MENU_ITEM = '[role="menuitem"]'
    DROPDOWN_MENU = '.dropdown-menu'
    MODAL_DIALOG = '[role="dialog"]'
    MODAL_CONTENT = '.modal-content'


class JavaScript:
    """JavaScript 코드 상수"""
    BUTTON_CLICK = 'button => button.click()'
    HIDE_POPUP_ARROWS = '''() => {
        const popupArrows = document.querySelectorAll('.popup-arrow');
        popupArrows.forEach(arrow => {
            arrow.style.display = 'none';
            arrow.style.pointerEvents = 'none';
        });
    }'''
    CLOSE_DROPDOWN_MENUS = '''() => {
        const menus = document.querySelectorAll('[role="menu"], .dropdown-menu, .popup');
        menus.forEach(menu => {
            if (menu.style.display !== 'none') {
                menu.style.display = 'none';
            }
        });
    }'''


class SonarQubeScraper:
    """SonarQube Background Tasks 페이지 스크래퍼"""
    
    def __init__(self, config: dict):
        self.config = config
        self.base_url = config['scraper']['url']
        
        # 자격증명 가져오기 (보안: config에서 가져오되, 없으면 빈 문자열)
        self.username = config['scraper'].get('username', '')
        self.password = config['scraper'].get('password', '')
        
        # 자격증명 검증
        if not self.username:
            raise ValueError("사용자명이 제공되지 않았습니다. CLI 인수(--username), 환경 변수(SONARQUBE_USERNAME), 또는 프롬프트를 사용하세요.")
        if not self.password:
            raise ValueError("비밀번호가 제공되지 않았습니다. CLI 인수(--password), 환경 변수(SONARQUBE_PASSWORD), 또는 프롬프트를 사용하세요.")
        
        self.headless = config['scraper']['headless']
        self.timeout = config['scraper']['wait_timeout']
        
        self.playwright: Optional[Playwright] = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None
        
        self.storage_manager = StorageManager(config)
        
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('logs/collector.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
        self.logger = logging.getLogger(__name__)
    
    async def initialize(self):
        """브라우저 초기화"""
        self.playwright = await async_playwright().start()
        self.browser = await self.playwright.chromium.launch(headless=self.headless)
        self.context = await self.browser.new_context(
            viewport={'width': 1920, 'height': 1080}
        )
        self.page = await self.context.new_page()
        self.logger.info("브라우저 초기화 완료")
    
    async def close(self):
        """리소스 정리 (순서대로 명시적으로 닫기)"""
        try:
            # Page 닫기
            if self.page:
                try:
                    # Page가 이미 닫혔는지 확인
                    try:
                        await asyncio.wait_for(self.page.close(), timeout=3.0)
                        self.logger.debug("Page 닫기 완료")
                    except (PlaywrightTimeoutError, PlaywrightError, asyncio.TimeoutError) as e:
                        # 이미 닫혔거나 오류가 발생한 경우 무시
                        error_str = str(e).lower()
                        error_type = type(e).__name__
                        if "closed" not in error_str and "Target" not in error_type:
                            self.logger.debug(f"Page 닫기 중 오류 (무시됨): {str(e)}")
                except (PlaywrightTimeoutError, PlaywrightError, asyncio.TimeoutError) as e:
                    self.logger.debug(f"Page 닫기 중 예외 (무시됨): {str(e)}")
                finally:
                    self.page = None
            
            # Context 닫기
            if self.context:
                try:
                    try:
                        await asyncio.wait_for(self.context.close(), timeout=3.0)
                        self.logger.debug("Context 닫기 완료")
                    except (PlaywrightTimeoutError, PlaywrightError, asyncio.TimeoutError) as e:
                        # 이미 닫혔거나 오류가 발생한 경우 무시
                        error_str = str(e).lower()
                        error_type = type(e).__name__
                        if "closed" not in error_str and "Target" not in error_type:
                            self.logger.debug(f"Context 닫기 중 오류 (무시됨): {str(e)}")
                except (PlaywrightTimeoutError, PlaywrightError, asyncio.TimeoutError) as e:
                    self.logger.debug(f"Context 닫기 중 예외 (무시됨): {str(e)}")
                finally:
                    self.context = None
            
            # Browser 닫기
            if self.browser:
                try:
                    try:
                        await asyncio.wait_for(self.browser.close(), timeout=3.0)
                        self.logger.debug("Browser 닫기 완료")
                    except (PlaywrightTimeoutError, PlaywrightError, asyncio.TimeoutError) as e:
                        # 이미 닫혔거나 오류가 발생한 경우 무시
                        error_str = str(e).lower()
                        error_type = type(e).__name__
                        if "closed" not in error_str and "Target" not in error_type:
                            self.logger.debug(f"Browser 닫기 중 오류 (무시됨): {str(e)}")
                except (PlaywrightTimeoutError, PlaywrightError, asyncio.TimeoutError) as e:
                    self.logger.debug(f"Browser 닫기 중 예외 (무시됨): {str(e)}")
                finally:
                    self.browser = None
            
            # Playwright 종료 (가장 마지막에)
            if self.playwright:
                try:
                    try:
                        # Playwright stop은 내부 연결을 정리하므로 더 신중하게 처리
                        await asyncio.wait_for(self.playwright.stop(), timeout=3.0)
                        self.logger.debug("Playwright 종료 완료")
                    except (asyncio.TimeoutError, PlaywrightTimeoutError, PlaywrightError, asyncio.exceptions.InvalidStateError) as e:
                        # InvalidStateError나 연결 관련 오류는 완전히 무시 (로깅 없음)
                        error_type = type(e).__name__
                        error_str = str(e).lower()
                        # InvalidStateError는 내부 연결 정리 중 발생하는 정상적인 상황
                        if error_type == "InvalidStateError" or "invalid state" in error_str:
                            pass  # 완전히 무시
                        elif "closed" in error_str or "Target" in error_type:
                            pass  # 완전히 무시
                        else:
                            self.logger.debug(f"Playwright 종료 중 오류 (무시됨): {str(e)}")
                except (PlaywrightTimeoutError, PlaywrightError, asyncio.exceptions.InvalidStateError) as e:
                    # 모든 예외 무시 (이미 종료된 경우)
                    error_type = type(e).__name__
                    if error_type != "InvalidStateError":
                        self.logger.debug(f"Playwright 종료 중 예외 (무시됨): {str(e)}")
                finally:
                    self.playwright = None
            
            # Windows에서 리소스 정리를 위한 추가 대기
            await asyncio.sleep(0.5)
            
            self.logger.info("모든 리소스 정리 완료")
            
        except (PlaywrightTimeoutError, PlaywrightError, asyncio.TimeoutError, asyncio.exceptions.InvalidStateError) as e:
            # 최상위 예외 처리 (모든 오류 무시)
            self.logger.debug(f"리소스 정리 중 최상위 예외 (무시됨): {str(e)}")
        finally:
            # 변수 초기화 보장
            self.page = None
            self.context = None
            self.browser = None
            self.playwright = None
    
    async def login(self) -> bool:
        """SonarQube 로그인"""
        try:
            self.logger.info(f"SonarQube 로그인 페이지 접속: {self.base_url}")
            await self.page.goto(self.base_url, wait_until='networkidle')
            
            # 로그인 폼 찾기 (여러 가능한 selector 시도)
            login_selectors = [
                'input[name="login"]',
                'input[type="text"][placeholder*="login"]',
                'input#login',
                '.login-form input[type="text"]'
            ]
            
            login_input = None
            for selector in login_selectors:
                try:
                    login_input = await self.page.query_selector(selector)
                    if login_input:
                        break
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            if not login_input:
                self.logger.error("로그인 입력 필드를 찾을 수 없음")
                return False
            
            # 사용자명 입력
            await login_input.fill(self.username)
            self.logger.info("사용자명 입력 완료")
            
            # 비밀번호 입력 (보안: 로그에 비밀번호 출력하지 않음)
            password_selectors = [
                'input[name="password"]',
                'input[type="password"]',
                'input#password',
                '.login-form input[type="password"]'
            ]
            
            for selector in password_selectors:
                try:
                    password_input = await self.page.query_selector(selector)
                    if password_input:
                        await password_input.fill(self.password)
                        break
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            self.logger.info("비밀번호 입력 완료 (보안: 비밀번호는 로그에 기록되지 않음)")
            
            # 로그인 폼 제출 (여러 방법 시도)
            login_success = False
            
            # 방법 1: 로그인 버튼 클릭
            login_button_selectors = [
                'button:has-text("Log in")',
                'button:has-text("로그인")',
                'button[type="submit"]',
                'button.login-button',
                'form button[type="submit"]',
                'button.button[type="submit"]'
            ]
            
            for selector in login_button_selectors:
                try:
                    button = await self.page.query_selector(selector)
                    if button:
                        await button.click()
                        login_success = True
                        self.logger.info(f"로그인 버튼 클릭: {selector}")
                        break
                except Exception as e:
                    self.logger.debug(f"로그인 버튼 클릭 실패 ({selector}): {str(e)}")
                    continue
            
            # 방법 2: 폼 제출
            if not login_success:
                try:
                    form = await self.page.query_selector('form.login-form, form')
                    if form:
                        await form.evaluate('form => form.submit()')
                        login_success = True
                        self.logger.info("폼 제출로 로그인 시도")
                except:
                    pass
            
            # 방법 3: Enter 키
            if not login_success:
                try:
                    password_input = await self.page.query_selector('input[type="password"]')
                    if password_input:
                        await password_input.press('Enter')
                        login_success = True
                        self.logger.info("Enter 키로 로그인 시도")
                except:
                    pass
            
            if not login_success:
                self.logger.error("로그인 폼 제출 실패")
                return False
            
            # 로그인 완료 대기 (더 긴 대기 시간)
            try:
                # 네비게이션 완료 대기
                await self.page.wait_for_load_state('networkidle', timeout=10000)
            except:
                pass
            
            await asyncio.sleep(5)  # 로그인 처리 대기 (더 긴 시간)
            
            # 로그인 성공 확인 (Background Tasks 페이지로 이동했는지 확인)
            current_url = self.page.url
            self.logger.info(f"로그인 후 URL: {current_url}")
            
            # 인증 오류 확인
            if 'authorizationError' in current_url:
                self.logger.error("인증 오류 발생. 계정 정보를 확인하세요.")
                # 스크린샷 저장
                await self.page.screenshot(path='logs/login_error.png')
                return False
            
            # 여전히 로그인 페이지에 있으면 실패
            if 'sessions/new' in current_url or 'login' in current_url.lower():
                self.logger.error("로그인 실패: 여전히 로그인 페이지에 있습니다")
                await self.page.screenshot(path='logs/login_failed.png')
                return False
            
            # Background Tasks 페이지로 이동 확인
            if 'background_tasks' not in current_url:
                self.logger.info("Background Tasks 페이지로 이동 중...")
                await self.page.goto(self.base_url, wait_until='networkidle')
                await asyncio.sleep(3)
            
            # 최종 확인
            final_url = self.page.url
            if 'background_tasks' in final_url:
                self.logger.info("로그인 완료 및 Background Tasks 페이지 접속 성공")
                return True
            else:
                self.logger.warning(f"예상치 못한 페이지: {final_url}")
                return False
            
        except Exception as e:
            self.logger.error(f"로그인 실패: {str(e)}")
            return False
    
    async def _select_date_from_calendar(self, date_str: str, is_start_date: bool = True):
        """캘린더에서 날짜 선택"""
        try:
            date_label = "Start Date" if is_start_date else "End Date"
            self.logger.info(f"{date_label} 설정 시도: {date_str}")
            
            # 이전 캘린더가 열려있으면 닫기 (여러 번 시도)
            for _ in range(3):
                try:
                    calendar = await self.page.query_selector(Selectors.CALENDAR)
                    if not calendar:
                        break
                    await self.page.keyboard.press('Escape')
                    await asyncio.sleep(0.5)
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"캘린더 닫기 시도 중 오류 (무시됨): {str(e)}")
                    break
            await asyncio.sleep(0.5)
            
            # 날짜 입력 필드 찾기 (HTML 구조 기반으로 정확하게 찾기)
            date_input = None
            
            # 방법 1: ID로 직접 찾기 (가장 정확)
            try:
                if is_start_date:
                    # Start Date는 보통 date-from 또는 첫 번째 입력 필드
                    date_input = await self.page.query_selector('input#date-from, input[id*="start" i], input[id*="from" i]')
                else:
                    # End Date는 date-to ID 사용
                    date_input = await self.page.query_selector('input#date-to, input[id*="end" i], input[id*="to" i]')
                
                if date_input:
                    self.logger.info(f"{date_label} 입력 필드 찾기 (ID 사용)")
            except Exception:
                pass
            
            # 방법 2: placeholder로 찾기
            if not date_input:
                try:
                    placeholder_text = "Start Date" if is_start_date else "End Date"
                    date_input = await self.page.query_selector(f'input[placeholder*="{placeholder_text}" i]')
                    if date_input:
                        self.logger.info(f"{date_label} 입력 필드 찾기 (placeholder 사용)")
                except Exception:
                    pass
            
            # 방법 3: class로 찾기 (date-input-control-input)
            if not date_input:
                try:
                    all_date_inputs = await self.page.query_selector_all('input.date-input-control-input, input[class*="date-input"]')
                    if all_date_inputs:
                        # Start Date는 첫 번째, End Date는 두 번째
                        idx = 0 if is_start_date else (1 if len(all_date_inputs) > 1 else 0)
                        if idx < len(all_date_inputs):
                            date_input = all_date_inputs[idx]
                            self.logger.info(f"{date_label} 입력 필드 찾기 (class 사용, 인덱스 {idx})")
                except Exception:
                    pass
            
            # 방법 4: 모든 입력 필드에서 인덱스로 찾기 (마지막 수단)
            if not date_input:
                try:
                    all_inputs = await self.page.query_selector_all('input[type="text"], input[readonly]')
                    if all_inputs:
                        # Start Date는 첫 번째, End Date는 두 번째
                        idx = 0 if is_start_date else (1 if len(all_inputs) > 1 else 0)
                        if idx < len(all_inputs):
                            date_input = all_inputs[idx]
                            self.logger.info(f"{date_label} 입력 필드 찾기 (인덱스 {idx} 사용)")
                except Exception:
                    pass
            
            if not date_input:
                self.logger.warning(f"{date_label} 입력 필드를 찾을 수 없음")
                return False
            
            # 입력 필드가 보이도록 스크롤
            try:
                await date_input.scroll_into_view_if_needed()
                await asyncio.sleep(0.3)
            except Exception:
                pass
            
            # 방법 1: 입력 필드 또는 캘린더 아이콘 클릭하여 캘린더 열기
            calendar_opened = False
            max_open_attempts = 5  # 재시도 횟수 증가
            
            for attempt in range(max_open_attempts):
                try:
                    # readonly 필드인 경우 캘린더 아이콘 클릭 시도
                    is_readonly = await date_input.get_attribute('readonly')
                    self.logger.debug(f"{date_label} readonly 속성: {is_readonly}")
                    
                    if is_readonly:
                        # 캘린더 아이콘 찾기 (여러 방법 시도)
                        icon_clicked = False
                        
                        # 방법 1: 입력 필드의 형제 요소에서 아이콘 찾기
                        try:
                            icon_handle = await date_input.evaluate_handle('''input => {
                                // 다음 형제 요소
                                let next = input.nextElementSibling;
                                if (next && (next.tagName === "SVG" || next.classList.contains("date-input-control-icon"))) {
                                    return next;
                                }
                                
                                // 이전 형제 요소
                                let prev = input.previousElementSibling;
                                if (prev && (prev.tagName === "SVG" || prev.classList.contains("date-input-control-icon"))) {
                                    return prev;
                                }
                                
                                // 부모의 자식 요소 중 아이콘
                                let parent = input.parentElement;
                                if (parent) {
                                    let icon = parent.querySelector("svg.date-input-control-icon, .date-input-control-icon, svg[class*='icon']");
                                    if (icon) return icon;
                                }
                                
                                return null;
                            }''')
                            
                            if icon_handle and icon_handle.as_element():
                                icon = icon_handle.as_element()
                                await icon.click()
                                self.logger.info(f"{date_label} 캘린더 아이콘 클릭 (형제 요소, 시도 {attempt+1})")
                                icon_clicked = True
                                await asyncio.sleep(1.5)
                        except Exception as e:
                            self.logger.debug(f"형제 요소 아이콘 찾기 실패: {str(e)}")
                        
                        # 방법 2: JavaScript로 직접 클릭 이벤트 발생
                        if not icon_clicked:
                            try:
                                await date_input.evaluate('''input => {
                                    // focus 이벤트
                                    input.focus();
                                    
                                    // click 이벤트
                                    const clickEvent = new MouseEvent("click", {
                                        bubbles: true,
                                        cancelable: true,
                                        view: window
                                    });
                                    input.dispatchEvent(clickEvent);
                                    
                                    // 부모 요소의 클릭 이벤트도 시도
                                    let parent = input.parentElement;
                                    if (parent) {
                                        parent.dispatchEvent(clickEvent);
                                    }
                                }''')
                                self.logger.info(f"{date_label} JavaScript 클릭 이벤트 발생 (시도 {attempt+1})")
                                await asyncio.sleep(1.5)
                            except Exception as e:
                                self.logger.debug(f"JavaScript 클릭 실패: {str(e)}")
                        
                        # 방법 3: 일반 클릭 시도
                        if not icon_clicked:
                            try:
                                await date_input.click()
                                self.logger.info(f"{date_label} 입력 필드 클릭 (시도 {attempt+1})")
                                await asyncio.sleep(1.5)
                            except Exception as e:
                                self.logger.debug(f"입력 필드 클릭 실패: {str(e)}")
                    else:
                        # readonly가 아닌 경우 (Start Date가 성공하는 방식)
                        try:
                            # JavaScript로 먼저 시도 (Start Date 성공 방식)
                            await date_input.evaluate('''input => {
                                input.focus();
                                const clickEvent = new MouseEvent("click", {
                                    bubbles: true,
                                    cancelable: true,
                                    view: window
                                });
                                input.dispatchEvent(clickEvent);
                            }''')
                            self.logger.info(f"{date_label} JavaScript 클릭 이벤트 발생 (시도 {attempt+1})")
                            await asyncio.sleep(1.5)
                        except Exception:
                            # JavaScript 실패 시 일반 클릭
                            await date_input.click()
                            self.logger.info(f"{date_label} 입력 필드 클릭 (시도 {attempt+1})")
                            await asyncio.sleep(1.5)
                    
                    # End Date인 경우 실제 마우스 클릭 시도 (사람이 클릭하면 성공한다는 점 반영)
                    # End Date는 보통 readonly이므로 SVG 아이콘을 우선적으로 찾아서 실제 클릭
                    if not is_start_date and not calendar_opened:
                        try:
                            # 입력 필드를 스크롤하여 보이게 함
                            await date_input.scroll_into_view_if_needed()
                            await asyncio.sleep(0.5)
                            
                            # 방법 1: SVG 아이콘을 Playwright로 실제 클릭 (우선 시도 - End Date는 보통 readonly)
                            try:
                                # 부모 요소에서 SVG 아이콘 찾기
                                icon_element = await date_input.evaluate_handle('''input => {
                                    let parent = input.parentElement;
                                    if (!parent) return null;
                                    
                                    // SVG 아이콘 찾기
                                    let icon = parent.querySelector('svg.date-input-control-icon, svg[class*="icon"], .date-input-control-icon, svg');
                                    if (icon) return icon;
                                    
                                    // 형제 요소 중 SVG 찾기
                                    let next = input.nextElementSibling;
                                    if (next && (next.tagName === "SVG" || next.classList.contains("date-input-control-icon"))) {
                                        return next;
                                    }
                                    
                                    let prev = input.previousElementSibling;
                                    if (prev && (prev.tagName === "SVG" || prev.classList.contains("date-input-control-icon"))) {
                                        return prev;
                                    }
                                    
                                    return null;
                                }''')
                                
                                if icon_element and icon_element.as_element():
                                    icon = icon_element.as_element()
                                    await icon.scroll_into_view_if_needed()
                                    await asyncio.sleep(0.3)
                                    await icon.click(timeout=3000)
                                    self.logger.info(f"{date_label} SVG 아이콘 실제 클릭 (Playwright, 시도 {attempt+1})")
                                    await asyncio.sleep(2)
                                else:
                                    # SVG 아이콘을 찾지 못한 경우 입력 필드 직접 클릭
                                    await date_input.click(force=True, timeout=3000)
                                    self.logger.info(f"{date_label} 입력 필드 실제 클릭 (Playwright, 시도 {attempt+1})")
                                    await asyncio.sleep(2)
                            except Exception as e1:
                                self.logger.debug(f"SVG 아이콘/입력 필드 클릭 실패: {str(e1)}")
                                
                                # 방법 2: 부모 요소 실제 클릭
                                try:
                                    parent = await date_input.evaluate_handle('input => input.parentElement')
                                    if parent and parent.as_element():
                                        await parent.as_element().scroll_into_view_if_needed()
                                        await asyncio.sleep(0.3)
                                        await parent.as_element().click(timeout=3000)
                                        self.logger.info(f"{date_label} 부모 요소 실제 클릭 (시도 {attempt+1})")
                                        await asyncio.sleep(2)
                                except Exception as e2:
                                    self.logger.debug(f"부모 요소 클릭 실패: {str(e2)}")
                                    
                                    # 방법 3: JavaScript로 SVG 아이콘 찾아서 클릭
                                    try:
                                        icon_clicked = await date_input.evaluate('''input => {
                                            let parent = input.parentElement;
                                            if (!parent) return false;
                                            
                                            let icon = parent.querySelector('svg.date-input-control-icon, svg[class*="icon"], svg');
                                            if (icon) {
                                                icon.click();
                                                return true;
                                            }
                                            
                                            // 형제 요소 중 SVG 찾기
                                            let next = input.nextElementSibling;
                                            if (next && (next.tagName === "SVG" || next.classList.contains("date-input-control-icon"))) {
                                                next.click();
                                                return true;
                                            }
                                            
                                            return false;
                                        }''')
                                        
                                        if icon_clicked:
                                            self.logger.info(f"{date_label} SVG 아이콘 클릭 (JavaScript, 시도 {attempt+1})")
                                            await asyncio.sleep(2)
                                        else:
                                            # 방법 4: JavaScript 이벤트 (기존 방식)
                                            await date_input.evaluate('''input => {
                                                input.focus();
                                                const clickEvent = new MouseEvent("click", {
                                                    bubbles: true,
                                                    cancelable: true,
                                                    view: window
                                                });
                                                input.dispatchEvent(clickEvent);
                                                
                                                let parent = input.parentElement;
                                                if (parent) {
                                                    parent.dispatchEvent(clickEvent);
                                                }
                                            }''')
                                            self.logger.info(f"{date_label} JavaScript 클릭 이벤트 (시도 {attempt+1})")
                                            await asyncio.sleep(2)
                                    except Exception as e3:
                                        self.logger.debug(f"JavaScript 클릭 실패: {str(e3)}")
                        except Exception as e:
                            self.logger.debug(f"End Date 클릭 시도 실패: {str(e)}")
                    
                    # 캘린더가 열렸는지 확인 (더 긴 타임아웃)
                    try:
                        # 여러 selector로 캘린더 확인
                        calendar_selectors = [
                            '.DayPicker',
                            '.date-input-calendar',
                            '[class*="DayPicker"]',
                            '[class*="calendar"]',
                            '[role="dialog"]',
                            'div[class*="DayPicker"]',
                        ]
                        
                        for selector in calendar_selectors:
                            try:
                                # 타임아웃 증가 (5초)
                                try:
                                    calendar = await self.page.wait_for_selector(selector, timeout=5000, state='visible')
                                    if calendar:
                                        # 실제로 보이는지 확인
                                        is_visible = await calendar.is_visible()
                                        if is_visible:
                                            calendar_opened = True
                                            self.logger.info(f"{date_label} 캘린더 열림 확인: {selector}")
                                            break
                                except Exception as e:
                                    # 브라우저가 닫힌 경우 예외 처리
                                    if "Target page" in str(e) or "closed" in str(e).lower() or "TargetClosedError" in str(type(e).__name__):
                                        # 브라우저가 닫혔으면 더 이상 시도하지 않음
                                        self.logger.warning(f"{date_label} 브라우저가 닫혔습니다. 캘린더 확인 중단")
                                        raise  # 상위로 전달
                                    # 타임아웃이나 다른 오류는 정상 (캘린더가 열리지 않음)
                                    continue
                            except Exception:
                                continue
                        
                        if calendar_opened:
                            break
                        else:
                            self.logger.warning(f"{date_label} 캘린더가 열리지 않음 (시도 {attempt+1}/{max_open_attempts})")
                            # 디버깅: 현재 페이지 상태 확인
                            if attempt == 0:
                                try:
                                    # 입력 필드 주변 HTML 확인
                                    input_html = await date_input.evaluate('''input => {
                                        let parent = input.parentElement;
                                        return parent ? parent.innerHTML.substring(0, 500) : "";
                                    }''')
                                    if input_html:
                                        self.logger.debug(f"{date_label} 입력 필드 주변 HTML: {input_html[:200]}")
                                except Exception:
                                    pass
                            
                            if attempt < max_open_attempts - 1:
                                await asyncio.sleep(1.5)  # 재시도 전 대기 시간 증가
                    except Exception as e:
                        self.logger.debug(f"캘린더 확인 실패: {str(e)}")
                        
                except Exception as e:
                    self.logger.debug(f"캘린더 열기 시도 {attempt+1} 실패: {str(e)}")
                    if attempt < max_open_attempts - 1:
                        await asyncio.sleep(1)
            
            if not calendar_opened:
                self.logger.error(f"{date_label} 캘린더를 열 수 없습니다")
                return False
            
            # 날짜 파싱
            from datetime import datetime
            # 날짜 형식 정규화 (YYYY-MM-DD)
            try:
                date_obj = datetime.strptime(date_str, "%Y-%m-%d")
            except ValueError:
                # 일자가 한 자리인 경우 처리 (2024-12-6 -> 2024-12-06)
                parts = date_str.split('-')
                if len(parts) == 3:
                    year, month, day = parts
                    date_str = f"{year}-{month.zfill(2)}-{day.zfill(2)}"
                    date_obj = datetime.strptime(date_str, "%Y-%m-%d")
                else:
                    raise
            
            year = date_obj.year
            month = date_obj.month
            day = date_obj.day
            month_name = date_obj.strftime("%B")  # December
            month_short = date_obj.strftime("%b")  # Dec
            
            self.logger.info(f"{date_label} 날짜 파싱 완료: {year}년 {month}월 {day}일")
            
            # DayPicker에서 올바른 월/년도로 이동
            try:
                    # DayPicker 컴포넌트 찾기
                    daypicker = await self.page.query_selector('.DayPicker, [class*="DayPicker"]')
                    if not daypicker:
                        # 캘린더 네비게이션 찾기
                        calendar_nav = await self.page.query_selector('.date-input-calendar-nav, [class*="calendar-nav"]')
                        if calendar_nav:
                            # 월/년도 드롭다운 또는 버튼 찾기
                            month_year_buttons = await calendar_nav.query_selector_all('button, select, [role="button"]')
                            
                            # 월 선택
                            for btn in month_year_buttons:
                                try:
                                    text = await btn.text_content()
                                    if text and (month_short in text or month_name[:3].lower() in text.lower() or str(month) in text):
                                        await btn.click()
                                        await asyncio.sleep(0.5)
                                        # 월 옵션 선택
                                        month_options = await self.page.query_selector_all(f'[role="option"]:has-text("{month_short}"), [role="option"]:has-text("{month_name}"), [role="option"]:has-text("{month}")')
                                        if month_options:
                                            await month_options[0].click()
                                            await asyncio.sleep(0.5)
                                        break
                                except Exception:
                                    continue
                            
                            # 년도 선택
                            for btn in month_year_buttons:
                                try:
                                    text = await btn.text_content()
                                    if text and str(year) in text:
                                        await btn.click()
                                        await asyncio.sleep(0.5)
                                        # 년도 옵션 선택
                                        year_options = await self.page.query_selector_all(f'[role="option"]:has-text("{year}")')
                                        if year_options:
                                            await year_options[0].click()
                                            await asyncio.sleep(0.5)
                                        break
                                except Exception:
                                    continue
                    
                    # 네비게이션 화살표로 월 이동 (드롭다운이 없는 경우)
                    # 현재 월이 목표 월이 아닌 경우 화살표 클릭
                    current_month_text = await self.page.evaluate('''() => {
                        const monthDisplay = document.querySelector('.date-input-calender-month, [class*="month"]');
                        return monthDisplay ? monthDisplay.textContent : '';
                    }''')
                    
                    if current_month_text:
                        current_month_num = None
                        for m in range(1, 13):
                            if datetime(2000, m, 1).strftime("%b") in current_month_text or datetime(2000, m, 1).strftime("%B") in current_month_text:
                                current_month_num = m
                                break
                        
                        if current_month_num and current_month_num != month:
                            # 화살표 버튼으로 월 이동
                            nav_buttons = await self.page.query_selector_all('.date-input-calendar-nav button, .button-icon')
                            # 이전/다음 월 버튼 찾기
                            for btn in nav_buttons:
                                try:
                                    # 목표 월까지 화살표 클릭
                                    clicks_needed = (month - current_month_num) % 12
                                    if clicks_needed > 6:
                                        clicks_needed = clicks_needed - 12  # 반대 방향
                                    
                                    # 오른쪽 화살표 (다음 월)
                                    if clicks_needed > 0:
                                        for _ in range(clicks_needed):
                                            right_arrow = await self.page.query_selector('.date-input-calendar-nav button:last-child, .button-icon:last-child')
                                            if right_arrow:
                                                await right_arrow.click()
                                                await asyncio.sleep(0.3)
                                    # 왼쪽 화살표 (이전 월)
                                    elif clicks_needed < 0:
                                        for _ in range(abs(clicks_needed)):
                                            left_arrow = await self.page.query_selector('.date-input-calendar-nav button:first-child, .button-icon:first-child')
                                            if left_arrow:
                                                await left_arrow.click()
                                                await asyncio.sleep(0.3)
                                    break
                                except Exception:
                                    continue
                    
            except Exception as e:
                self.logger.debug(f"월/년도 이동 실패 (계속 진행): {str(e)}")
            
            await asyncio.sleep(1.5)  # 캘린더 업데이트 대기
            
            # 날짜 선택 시도 (여러 방법)
            date_selected = False
                
            # 방법 1-1: aria-label로 찾기 (가장 정확)
            try:
                    # 여러 패턴 시도
                    aria_patterns = [
                        f'button[aria-label*="{year}"][aria-label*="{month}"][aria-label*="{day}"]',
                        f'button[aria-label*="{day}"][aria-label*="{month_short}"]',
                        f'button[aria-label*="{day}"][aria-label*="{month_name}"]',
                        f'button[aria-label*="December 6, 2024"]',
                        f'button[aria-label*="Dec 6, 2024"]',
                        f'button[aria-label*="{day}"]',
                    ]
                    for pattern in aria_patterns:
                        try:
                            date_button = await self.page.query_selector(pattern)
                            if date_button:
                                is_visible = await date_button.is_visible()
                                if is_visible:
                                    await date_button.click()
                                    date_selected = True
                                    self.logger.info(f"{date_label} 날짜 선택 완료 (aria-label): {date_str}")
                                    break
                        except Exception:
                            continue
            except Exception:
                pass
            
            # 방법 1-2: DayPicker의 날짜 버튼 찾기
            if not date_selected:
                try:
                    # DayPicker 내부의 날짜 버튼 찾기
                    daypicker = await self.page.query_selector('.DayPicker, [class*="DayPicker"]')
                    if daypicker:
                        # DayPicker 내부의 모든 버튼 찾기
                        date_buttons = await daypicker.query_selector_all('button, [role="button"], [role="gridcell"]')
                        for btn in date_buttons:
                            try:
                                text = await btn.text_content()
                                # 정확한 일자와 일치하는지 확인
                                if text and str(day) == text.strip():
                                    # aria-label이나 title에서 날짜 정보 확인
                                    aria_label = await btn.get_attribute('aria-label') or ''
                                    title = await btn.get_attribute('title') or ''
                                    
                                    # 월/년도 정보가 포함되어 있는지 확인
                                    if (str(year) in aria_label or str(year) in title or 
                                        month_short in aria_label or month_short in title or
                                        str(month) in aria_label or str(month) in title):
                                        await btn.click()
                                        date_selected = True
                                        self.logger.info(f"{date_label} 날짜 선택 완료 (DayPicker 버튼): {date_str}")
                                        break
                                    # 월 정보가 없어도 일자가 정확히 일치하면 선택
                                    elif text.strip() == str(day):
                                        await btn.click()
                                        date_selected = True
                                        self.logger.info(f"{date_label} 날짜 선택 완료 (DayPicker 일자): {date_str}")
                                        break
                            except Exception:
                                continue
                except Exception:
                    pass
            
            # 방법 1-3: gridcell에서 찾기
            if not date_selected:
                try:
                    gridcells = await self.page.query_selector_all('[role="gridcell"]')
                    for cell in gridcells:
                        try:
                            text = await cell.text_content()
                            if text and str(day) == text.strip():
                                # aria-label 확인
                                aria_label = await cell.get_attribute('aria-label') or ''
                                if str(year) in aria_label or month_short in aria_label:
                                    await cell.click()
                                    date_selected = True
                                    self.logger.info(f"{date_label} 날짜 선택 완료 (gridcell): {date_str}")
                                    break
                        except Exception:
                            continue
                except Exception:
                    pass
            
            # 방법 1-4: 텍스트로 찾기 (마지막 수단)
            if not date_selected:
                try:
                    # DayPicker 내부에서만 찾기
                    daypicker = await self.page.query_selector('.DayPicker, [class*="DayPicker"]')
                    search_container = daypicker if daypicker else self.page
                    
                    date_elements = await search_container.query_selector_all(f'button:has-text("{day}"), td:has-text("{day}"), div:has-text("{day}")')
                    for elem in date_elements:
                        try:
                            text = await elem.text_content()
                            # 정확히 일자만 포함하는지 확인 (예: "6"만, "16"이 아닌)
                            if text and text.strip() == str(day):
                                await elem.click()
                                date_selected = True
                                self.logger.info(f"{date_label} 날짜 선택 완료 (텍스트): {date_str}")
                                break
                        except Exception:
                            continue
                except Exception:
                    pass
            
            # 방법 1-5: JavaScript로 직접 날짜 클릭 (최후의 수단)
            if not date_selected:
                try:
                    self.logger.info(f"{date_label} JavaScript로 날짜 {day} 직접 클릭 시도")
                    # DayPicker 내부에서 JavaScript로 날짜 찾기 및 클릭
                    clicked = await self.page.evaluate(f'''() => {{
                        const daypicker = document.querySelector('.DayPicker, [class*="DayPicker"]');
                        if (!daypicker) return false;
                        
                        // 모든 클릭 가능한 요소 찾기
                        const allElements = daypicker.querySelectorAll('button, [role="button"], [role="gridcell"], td, div');
                        const targetDay = {day};
                        for (let elem of allElements) {{
                            const text = elem.textContent?.trim();
                            if (text === String(targetDay)) {{
                                // 보이는지 확인
                                const rect = elem.getBoundingClientRect();
                                if (rect.width > 0 && rect.height > 0) {{
                                    elem.click();
                                    return true;
                                }}
                            }}
                        }}
                        return false;
                    }}''')
                    
                    if clicked:
                        date_selected = True
                        self.logger.info(f"{date_label} 날짜 선택 완료 (JavaScript): {date_str}")
                        await asyncio.sleep(0.5)
                except Exception as e:
                    self.logger.debug(f"JavaScript 날짜 클릭 실패: {str(e)}")
                    pass
            
            if date_selected:
                await asyncio.sleep(1.2)  # 날짜 선택 후 UI 업데이트 대기
                
                # 캘린더가 자동으로 닫히는지 확인
                calendar_open = await self.page.query_selector('.DayPicker, .date-input-calendar, [class*="DayPicker"]')
                if calendar_open:
                    await self.page.keyboard.press('Escape')
                    await asyncio.sleep(0.5)
                
                # 입력 필드 값 확인 (여러 번 시도)
                value_set = False
                for retry in range(3):
                    try:
                        input_value = await date_input.input_value()
                        if input_value:
                            self.logger.info(f"{date_label} 입력 필드 값 확인 (시도 {retry+1}): {input_value}")
                            # 값이 설정되었는지 확인 (일자, 월, 년도 중 하나라도 포함되면 성공)
                            if (str(day) in input_value or 
                                month_short in input_value or 
                                str(month) in input_value or
                                str(year) in input_value):
                                value_set = True
                                self.logger.info(f"{date_label} 날짜 선택 성공: {input_value}")
                                break
                        await asyncio.sleep(0.5)  # 재시도 전 대기
                    except Exception as e:
                        self.logger.debug(f"입력 필드 값 확인 실패 (시도 {retry+1}): {str(e)}")
                        await asyncio.sleep(0.5)
                
                if value_set:
                    return True
                else:
                    self.logger.warning(f"{date_label} 입력 필드 값이 설정되지 않았습니다. 재시도합니다.")
                    # 재시도하지 않고 False 반환 (상위에서 재시도할 수 있도록)
                    return False
            
            # readonly 필드이므로 JavaScript로 직접 설정 불가
            # 캘린더에서 날짜를 클릭하는 방법만 사용
            self.logger.warning(f"{date_label} 날짜 선택 실패: 캘린더에서 날짜를 클릭할 수 없었습니다")
            
            # 디버깅을 위한 정보 수집
            try:
                # 현재 캘린더 상태 확인
                daypicker = await self.page.query_selector('.DayPicker, [class*="DayPicker"]')
                if daypicker:
                    calendar_html = await daypicker.inner_html()
                    self.logger.debug(f"{date_label} 캘린더 HTML (일부): {calendar_html[:500]}")
                
                # 스크린샷 저장
                screenshot_path = f'logs/date_selection_failed_{date_label.lower().replace(" ", "_")}.png'
                await self.page.screenshot(path=screenshot_path, full_page=True)
                self.logger.info(f"디버깅 스크린샷 저장: {screenshot_path}")
            except Exception as e:
                self.logger.debug(f"디버깅 정보 수집 실패: {str(e)}")
            
            return False
            
        except Exception as e:
            self.logger.error(f"캘린더 날짜 선택 실패: {str(e)}")
            return False
    
    async def set_date_range(self, start_date: str, end_date: str):
        """날짜 범위 설정 (캘린더 방식)"""
        try:
            self.logger.info(f"날짜 범위 설정 시작: {start_date} ~ {end_date}")
            
            # 페이지가 완전히 로드될 때까지 대기
            await self.page.wait_for_load_state('networkidle')
            await asyncio.sleep(2)
            
            # Start Date 선택
            start_selected = await self._select_date_from_calendar(start_date, is_start_date=True)
            if not start_selected:
                self.logger.warning("Start Date 선택 실패")
            
            # Start Date 선택 후 충분히 대기 (캘린더가 완전히 닫힐 때까지)
            # 캘린더가 완전히 닫혔는지 확인 (End Date 클릭 전 필수)
            for _ in range(10):
                try:
                    calendar = await self.page.query_selector('.DayPicker, .date-input-calendar, [class*="DayPicker"]')
                    if not calendar:
                        # 캘린더가 보이지 않는지 다시 한 번 확인
                        await asyncio.sleep(0.5)
                        calendar = await self.page.query_selector('.DayPicker, .date-input-calendar, [class*="DayPicker"]')
                        if not calendar:
                            break
                    await self.page.keyboard.press('Escape')
                    await asyncio.sleep(0.5)
                except Exception:
                    break
            await asyncio.sleep(2.5)  # 추가 대기 (End Date 클릭 전 충분한 대기)
            
            # End Date 선택 (시작일과 종료일이 같은 경우 한 번만 선택)
            if start_date == end_date:
                self.logger.info("시작일과 종료일이 동일하므로 End Date는 Start Date와 동일하게 설정됨")
                # 같은 날짜이지만 End Date 필드에도 설정해야 할 수 있음
                end_selected = await self._select_date_from_calendar(end_date, is_start_date=False)
                if not end_selected:
                    self.logger.warning("End Date 선택 실패 (시작일과 동일한 경우), 재시도합니다")
                    # 재시도
                    await asyncio.sleep(2)
                    end_selected = await self._select_date_from_calendar(end_date, is_start_date=False)
                    if not end_selected:
                        self.logger.error("End Date 선택 실패: 프로그램을 종료합니다")
                        raise Exception("End Date 입력 실패: 날짜 범위 설정이 불가능합니다")
            else:
                end_selected = await self._select_date_from_calendar(end_date, is_start_date=False)
                if not end_selected:
                    self.logger.warning("End Date 선택 실패, 재시도합니다")
                    await asyncio.sleep(2)
                    end_selected = await self._select_date_from_calendar(end_date, is_start_date=False)
                    if not end_selected:
                        self.logger.error("End Date 선택 실패: 프로그램을 종료합니다")
                        raise Exception("End Date 입력 실패: 날짜 범위 설정이 불가능합니다")
            
            # 날짜 설정 후 추가 대기
            await asyncio.sleep(1)
            
            # Reload 버튼 클릭하여 조회
            await asyncio.sleep(1)
            reload_selectors = [
                ('role', 'button', {'name': 'Reload'}),
                ('locator', 'button:has-text("Reload")', {}),
                ('locator', 'button:has-text("조회")', {}),
                ('locator', 'button[type="submit"]', {}),
                ('locator', 'button', {}),
            ]
            
            reload_clicked = False
            for method, selector, options in reload_selectors:
                try:
                    if method == 'role':
                        button = self.page.get_by_role(selector, **options)
                        await button.click()
                        reload_clicked = True
                        self.logger.info("Reload 버튼 클릭")
                        break
                    else:
                        button = await self.page.query_selector(selector)
                        if button:
                            await button.click()
                            reload_clicked = True
                            self.logger.info("Reload 버튼 클릭")
                            break
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            if not reload_clicked:
                self.logger.warning("Reload 버튼을 찾을 수 없음. Enter 키로 시도")
                await self.page.keyboard.press('Enter')
            
            # 조회 완료 대기
            await asyncio.sleep(3)
            await self.page.wait_for_load_state('networkidle')
            self.logger.info("날짜 조회 완료")
            
        except Exception as e:
            self.logger.error(f"날짜 설정 실패: {str(e)}")
            # End Date 입력 실패 시 프로그램 종료
            if "End Date 입력 실패" in str(e):
                self.logger.error("End Date 입력 실패로 인해 프로그램을 종료합니다")
                raise  # 예외를 상위로 전달하여 프로그램 종료
            # 다른 오류는 경고만 출력
            self.logger.warning("날짜 설정 실패했지만 계속 진행합니다")
    
    async def _click_show_more(self) -> bool:
        """Show More 버튼 클릭하여 더 많은 데이터 로드"""
        try:
            # Show More 버튼 찾기
            show_more_selectors = [
                'button:has-text("Show More")',
                'button:has-text("show more")',
                'button:has-text("더 보기")',
                '[role="button"]:has-text("Show More")',
                'a:has-text("Show More")',
                'button[class*="show-more"]',
                'button[class*="load-more"]',
            ]
            
            for selector in show_more_selectors:
                try:
                    button = await self.page.query_selector(selector)
                    if button:
                        is_visible = await button.is_visible()
                        if is_visible:
                            # 버튼이 보이는지 확인
                            await button.scroll_into_view_if_needed()
                            await asyncio.sleep(0.5)
                            
                            # JavaScript로 클릭 (더 안정적)
                            try:
                                await button.evaluate(JavaScript.BUTTON_CLICK)
                            except (PlaywrightTimeoutError, PlaywrightError) as e:
                                self.logger.debug(f"JavaScript 클릭 실패, 일반 클릭 시도: {str(e)}")
                                await button.click()
                            
                            self.logger.info("Show More 버튼 클릭")
                            await asyncio.sleep(2)  # 데이터 로드 대기
                            await self.page.wait_for_load_state('networkidle', timeout=5000)
                            return True
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            return False
            
        except Exception as e:
            self.logger.debug(f"Show More 버튼 클릭 실패: {str(e)}")
            return False
    
    async def collect_table_data(self) -> List[Dict]:
        """테이블에서 데이터 수집 (Status, Task, ID, Submitter, Submitted, Started, Finished, Duration)"""
        try:
            self.logger.info("테이블 데이터 수집 시작")
            
            # 페이지 스크롤하여 테이블이 로드되도록 함
            await self.page.evaluate('window.scrollTo(0, document.body.scrollHeight)')
            await asyncio.sleep(1)
            await self.page.evaluate('window.scrollTo(0, 0)')
            await asyncio.sleep(1)
            
            # 테이블 로드 대기 (여러 selector 시도, 더 긴 타임아웃)
            table_found = False
            table_selectors = [
                Selectors.TABLE_ROW,
                'table tr',
                'tbody tr',
                '[role="row"]',
                'table',
                'tbody',
            ]
            
            # 먼저 테이블 요소 자체가 있는지 확인
            for selector in table_selectors:
                try:
                    # 더 긴 타임아웃으로 시도
                    await self.page.wait_for_selector(selector, timeout=15000, state='attached')
                    # 실제로 보이는지 확인
                    elements = await self.page.query_selector_all(selector)
                    if elements and len(elements) > 0:
                        # 첫 번째 요소가 보이는지 확인
                        is_visible = await elements[0].is_visible()
                        if is_visible:
                            table_found = True
                            self.logger.info(f"테이블 발견: {selector} (요소 수: {len(elements)})")
                            break
                except Exception as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            if not table_found:
                self.logger.warning("테이블을 찾을 수 없음. 페이지 구조 확인 필요")
                # 스크린샷 저장 (디버깅용)
                await self.page.screenshot(path='logs/page_screenshot.png', full_page=True)
                self.logger.info("스크린샷 저장: logs/page_screenshot.png")
                # 페이지 HTML 일부 저장 (디버깅용)
                try:
                    html_content = await self.page.content()
                    with open('logs/page_html_debug.html', 'w', encoding='utf-8') as f:
                        f.write(html_content[:100000])  # 처음 100KB 저장
                    self.logger.info("HTML 저장: logs/page_html_debug.html")
                except:
                    pass
                return []
            
            await asyncio.sleep(3)  # 테이블 렌더링 대기 (더 긴 대기)
            
            # Show More 버튼이 있는지 확인하고 모든 데이터 로드
            max_clicks = 1000  # 최대 클릭 횟수 (무한 루프 방지)
            click_count = 0
            
            while click_count < max_clicks:
                # Show More 버튼 클릭 시도
                if await self._click_show_more():
                    click_count += 1
                    self.logger.info(f"Show More 버튼 클릭 ({click_count}회)")
                    await asyncio.sleep(1)  # 추가 대기
                else:
                    # Show More 버튼이 없으면 모든 데이터 로드 완료
                    break
            
            if click_count > 0:
                self.logger.info(f"총 {click_count}회 Show More 버튼 클릭하여 모든 데이터 로드 완료")
            
            # 모든 행 수집 (헤더 행 제외)
            rows = await self.page.query_selector_all(Selectors.TABLE_ROW)
            if not rows:
                # tbody가 없는 경우
                all_rows = await self.page.query_selector_all('table tr')
                # 첫 번째 행(헤더) 제외
                rows = all_rows[1:] if len(all_rows) > 1 else []
            if not rows:
                rows = await self.page.query_selector_all('tbody tr')
                # 첫 번째 행(헤더) 제외
                rows = rows[1:] if len(rows) > 1 else []
            
            # 빈 행 제거
            rows = [r for r in rows if r]
            
            self.logger.info(f"발견된 행 수: {len(rows)}")
            
            if len(rows) == 0:
                self.logger.warning("테이블에 데이터 행이 없습니다. 날짜 필터 결과가 비어있을 수 있습니다.")
                # 스크린샷 저장
                await self.page.screenshot(path='logs/page_screenshot_no_rows.png')
                return []
            
            table_data = []
            
            for idx, row in enumerate(rows):
                try:
                    # 각 셀 데이터 수집
                    cells = await row.query_selector_all('td')
                    
                    if len(cells) < 8:
                        self.logger.warning(f"행 {idx + 1}: 충분한 셀이 없음 (expected 8, found {len(cells)})")
                        continue
                    
                    # Status는 배지의 텍스트를 추출
                    status = ''
                    try:
                        status_badge = await cells[0].query_selector('span.badge')
                        if status_badge:
                            status = await status_badge.text_content() or ''
                        else:
                            status = await cells[0].text_content() or ''
                    except:
                        status = await cells[0].text_content() or ''
                    
                    data = {
                        'row_index': idx + 1,
                        'status': status.strip(),
                        'task': (await cells[1].text_content() if cells[1] else '').strip(),
                        'id': (await cells[2].text_content() if cells[2] else '').strip(),
                        'submitter': (await cells[3].text_content() if cells[3] else '').strip(),
                        'submitted': (await cells[4].text_content() if cells[4] else '').strip(),
                        'started': (await cells[5].text_content() if cells[5] else '').strip(),
                        'finished': (await cells[6].text_content() if cells[6] else '').strip(),
                        'duration': (await cells[7].text_content() if cells[7] else '').strip(),
                        'scanned_at': datetime.now().isoformat()
                    }
                    
                    table_data.append(data)
                    self.logger.debug(f"행 {idx + 1} 데이터 수집 완료: {data.get('id', 'unknown')}")
                    
                except Exception as e:
                    self.logger.warning(f"행 {idx + 1} 수집 중 오류: {str(e)}")
                    continue
            
            self.logger.info(f"총 {len(table_data)}개 행 수집 완료")
            return table_data
            
        except Exception as e:
            self.logger.error(f"테이블 데이터 수집 실패: {str(e)}")
            return []
    
    async def _close_all_popups(self):
        """열려있는 모든 팝업/드롭다운 닫기"""
        try:
            # popup-arrow 요소 제거 또는 숨기기
            await self.page.evaluate(JavaScript.HIDE_POPUP_ARROWS)
            
            # 열려있는 드롭다운 메뉴 닫기
            await self.page.evaluate(JavaScript.CLOSE_DROPDOWN_MENUS)
            
            # Escape 키로 닫기 시도
            await self.page.keyboard.press('Escape')
            await asyncio.sleep(0.3)
            
        except (PlaywrightTimeoutError, PlaywrightError) as e:
            self.logger.debug(f"팝업 닫기 중 오류 (무시됨): {str(e)}")
    
    async def collect_scanner_context(self, task_rows: List[Dict]) -> List[Dict]:
        """각 작업의 Scanner Context 수집"""
        try:
            self.logger.info(f"Scanner Context 수집 시작 (총 {len(task_rows)}개 작업)")
            
            context_data = []
            
            # 각 행을 순회하며 오른쪽 끝의 설정 버튼 클릭
            for idx, task_data in enumerate(task_rows):
                try:
                    self.logger.info(f"작업 {idx + 1}/{len(task_rows)} (ID: {task_data.get('id', 'unknown')})")
                    
                    # 이전 팝업/드롭다운 닫기
                    await self._close_all_popups()
                    await asyncio.sleep(0.5)
                    
                    # 해당 행의 오른쪽 끝 버튼 찾기 (설정 아이콘/드롭다운)
                    # ID를 기준으로 행 찾기 시도 (더 안정적)
                    task_id = task_data.get('id', '').strip()
                    row = None
                    
                    if task_id:
                        # ID로 행 찾기
                        try:
                            rows = await self.page.query_selector_all(Selectors.TABLE_ROW)
                            for r in rows:
                                cells = await r.query_selector_all('td')
                                if len(cells) >= 3:
                                    cell_id = await cells[2].text_content()
                                    if cell_id and cell_id.strip() == task_id:
                                        row = r
                                        break
                        except:
                            pass
                    
                    # ID로 찾지 못한 경우 인덱스로 찾기
                    if not row:
                        rows = await self.page.query_selector_all(Selectors.TABLE_ROW)
                        if idx >= len(rows):
                            self.logger.warning(f"행 {idx + 1}을 찾을 수 없음 (ID: {task_id})")
                            continue
                        row = rows[idx]
                    cells = await row.query_selector_all('td')
                    
                    if not cells:
                        self.logger.warning(f"행 {idx + 1}에 셀이 없음")
                        continue
                    
                    # 마지막 셀에서 버튼 찾기
                    last_cell = cells[-1]
                    buttons = await last_cell.query_selector_all('button')
                    
                    if not buttons:
                        clickable = await last_cell.query_selector('[role="button"], button, a')
                        if clickable:
                            buttons = [clickable]
                    
                    if not buttons:
                        self.logger.warning(f"행 {idx + 1}에서 버튼을 찾을 수 없음")
                        continue
                    
                    # JavaScript를 사용하여 직접 클릭 (popup-arrow 우회)
                    try:
                        # 먼저 popup-arrow 숨기기
                        await self.page.evaluate(JavaScript.HIDE_POPUP_ARROWS)
                        
                        # JavaScript로 직접 클릭
                        await buttons[0].evaluate(JavaScript.BUTTON_CLICK)
                        await asyncio.sleep(1)  # 팝업/드롭다운 표시 대기
                    except (PlaywrightTimeoutError, PlaywrightError) as e:
                        # JavaScript 클릭 실패 시 일반 클릭 시도
                        self.logger.debug(f"JavaScript 클릭 실패, 일반 클릭 시도: {str(e)}")
                        try:
                            await buttons[0].click(timeout=5000)  # 짧은 타임아웃
                            await asyncio.sleep(1)
                        except (PlaywrightTimeoutError, PlaywrightError) as e2:
                            self.logger.warning(f"버튼 클릭 실패: {str(e2)}")
                            continue
                    
                    # Scanner context를 트리거하는 옵션 찾기
                    # "Show scanner context" 또는 "Scanner context" 텍스트 찾기
                    await asyncio.sleep(1.5)  # 드롭다운 메뉴 표시 대기 (1초 -> 1.5초)
                    
                    # popup-arrow 다시 숨기기 (드롭다운이 열린 후)
                    await self.page.evaluate(JavaScript.HIDE_POPUP_ARROWS)
                    
                    # 드롭다운 메뉴가 열렸는지 확인
                    menu_visible = False
                    menu_selectors = [
                        '[role="menu"]',
                        '[role="menuitem"]',
                        '.dropdown-menu',
                        '[class*="menu"]',
                        '[class*="dropdown"]'
                    ]
                    for menu_selector in menu_selectors:
                        try:
                            menu = await self.page.query_selector(menu_selector)
                            if menu:
                                is_visible = await menu.is_visible()
                                if is_visible:
                                    menu_visible = True
                                    self.logger.debug(f"드롭다운 메뉴 확인: {menu_selector}")
                                    break
                        except:
                            continue
                    
                    if not menu_visible:
                        self.logger.debug(f"작업 {idx + 1} (ID: {task_id}): 드롭다운 메뉴가 열리지 않음")
                    
                    # 드롭다운 메뉴의 모든 옵션 로깅 (디버깅용)
                    try:
                        all_menu_items = await self.page.query_selector_all('[role="menuitem"], .menu-item, .dropdown-item, li[role="menuitem"]')
                        if all_menu_items:
                            menu_texts = []
                            for item in all_menu_items[:10]:  # 최대 10개만
                                try:
                                    text = await item.text_content()
                                    if text and text.strip():
                                        menu_texts.append(text.strip())
                                except:
                                    pass
                            if menu_texts:
                                self.logger.debug(f"작업 {idx + 1} 드롭다운 메뉴 옵션: {', '.join(menu_texts)}")
                    except:
                        pass
                    
                    menu_options = [
                        'text=/Show scanner context/i',
                        'text=/Scanner context/i',
                        'text=/scanner context/i',
                        '[role="menuitem"]:has-text("scanner context")',
                        '[role="menuitem"]:has-text("Scanner Context")',
                        'button:has-text("scanner context")',
                        'a:has-text("scanner context")',
                        'li:has-text("scanner context")',
                        'div:has-text("scanner context")',
                        # 추가 패턴
                        '[role="menuitem"]:has-text("Show scanner")',
                        '[role="menuitem"]:has-text("Scanner")',
                        'button:has-text("Scanner")',
                        'a:has-text("Scanner")'
                    ]
                    
                    context_button = None
                    for option_selector in menu_options:
                        try:
                            if option_selector.startswith('text='):
                                # get_by_text 사용
                                text_pattern = option_selector.replace('text=/', '').replace('/i', '').strip()
                                try:
                                    context_button_locator = self.page.get_by_text(text_pattern, exact=False)
                                    if await context_button_locator.count() > 0:
                                        context_button = await context_button_locator.first.element_handle()
                                        self.logger.debug(f"Scanner context 버튼 발견 (text=): {text_pattern}")
                                        break
                                except:
                                    continue
                            else:
                                context_button = await self.page.query_selector(option_selector)
                                if context_button:
                                    is_visible = await context_button.is_visible()
                                    if is_visible:
                                        self.logger.debug(f"Scanner context 버튼 발견 (selector): {option_selector}")
                                        break
                                    else:
                                        context_button = None
                        except:
                            continue
                    
                    if not context_button:
                        # 클릭 가능한 모든 요소에서 텍스트 검색
                        all_clickables = await self.page.query_selector_all('[role="menuitem"], button, a, li, div[role="button"], .menu-item, .dropdown-item')
                        for clickable in all_clickables:
                            try:
                                is_visible = await clickable.is_visible()
                                if not is_visible:
                                    continue
                                    
                                text = await clickable.text_content()
                                if text and ('scanner' in text.lower() and 'context' in text.lower()):
                                    context_button = clickable
                                    self.logger.info(f"Scanner context 버튼 발견 (전체 검색): {text.strip()}")
                                    break
                            except:
                                continue
                    
                    if context_button:
                        # JavaScript로 직접 클릭 (popup-arrow 우회)
                        try:
                            await context_button.evaluate(JavaScript.BUTTON_CLICK)
                        except (PlaywrightTimeoutError, PlaywrightError) as e:
                            # JavaScript 클릭 실패 시 일반 클릭
                            try:
                                await context_button.click(timeout=5000)
                            except (PlaywrightTimeoutError, PlaywrightError) as e2:
                                self.logger.warning(f"Scanner context 버튼 클릭 실패: {str(e2)}")
                                await self._close_all_popups()
                                continue
                        
                        await asyncio.sleep(2)  # 모달 로딩 대기
                        
                        # Modal에서 텍스트 수집
                        context_text = await self._extract_context_text()
                        
                        context_data.append({
                            'task_id': task_data.get('id', ''),
                            'task_name': task_data.get('task', ''),
                            'context': context_text,
                            'collected_at': datetime.now().isoformat()
                        })
                        
                        self.logger.info(f"작업 ID {task_data.get('id', 'unknown')} 컨텍스트 수집 완료")
                        
                        # Modal 닫기
                        await self._close_context_modal()
                        await self._close_all_popups()  # 추가 정리
                    else:
                        await self._close_all_popups()
                        # 실패 원인 상세 로깅
                        self.logger.warning(f"행 {idx + 1} (ID: {task_id}): Scanner context 버튼을 찾을 수 없음")
                        self.logger.debug(f"작업 {idx + 1} 실패 상세: 드롭다운 메뉴 표시={menu_visible}, 작업 이름={task_data.get('task', 'unknown')}")
                        
                        # 일부 작업은 Scanner context 옵션이 없을 수 있음 (정상적인 경우)
                        # 빈 컨텍스트로 추가하여 작업 정보는 보존
                        context_data.append({
                            'task_id': task_data.get('id', ''),
                            'task_name': task_data.get('task', ''),
                            'context': '',  # 빈 컨텍스트
                            'collected_at': datetime.now().isoformat(),
                            'note': 'Scanner context 옵션 없음 또는 찾을 수 없음'
                        })
                        self.logger.debug(f"작업 {idx + 1} (ID: {task_id}): 빈 컨텍스트로 추가됨")
                    
                except (PlaywrightTimeoutError, PlaywrightError, ValueError) as e:
                    self.logger.error(f"작업 {idx + 1} 컨텍스트 수집 실패: {str(e)}")
                    # 실패한 작업은 스킵하고 계속 진행
                    try:
                        await self._close_all_popups()
                        await asyncio.sleep(0.5)
                    except (PlaywrightTimeoutError, PlaywrightError) as cleanup_error:
                        self.logger.debug(f"정리 중 오류 (무시됨): {str(cleanup_error)}")
                    continue
            
            self.logger.info(f"총 {len(context_data)}개 Scanner Context 수집 완료")
            return context_data
            
        except (PlaywrightTimeoutError, PlaywrightError, ValueError) as e:
            self.logger.error(f"Scanner Context 수집 실패: {str(e)}")
            return []
    
    async def _extract_context_text(self) -> str:
        """Modal 또는 팝업에서 텍스트 추출"""
        try:
            context_selectors = [
                '[role="dialog"]',
                '.modal-content',
                '.modal-dialog',
                '[class*="modal"]',
                '[class*="scanner"]',
                '[class*="context"]'
            ]
            
            modal_element = None
            for selector in context_selectors:
                try:
                    modal_element = await self.page.query_selector(selector)
                    if modal_element:
                        break
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            if not modal_element:
                self.logger.warning("Modal 요소를 찾을 수 없음")
                return ""
            
            text_selectors = [
                'pre',
                'code',
                '.content',
                '[class*="text"]',
                'div[style*="overflow"]',
                'div'
            ]
            
            all_text = ""
            
            for selector in text_selectors:
                try:
                    elements = await modal_element.query_selector_all(selector)
                    if elements:
                        for elem in elements:
                            text = await elem.text_content()
                            if text and text.strip():
                                all_text += text.strip() + "\n"
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            if not all_text:
                all_text = await modal_element.text_content() or ""
            
            return all_text.strip()
                
        except Exception as e:
            self.logger.warning(f"컨텍스트 텍스트 추출 실패: {str(e)}")
            return ""
    
    async def _close_context_modal(self):
        """Modal 닫기"""
        try:
            close_button_selectors = [
                'button:has-text("Close")',
                'button[aria-label="Close"]',
                'button.close',
                'button[class*="close"]',
                'button:has-text("×")',
                'button:has-text("✕")',
                '[role="button"][aria-label*="close"]',
                '.modal-header button',
                '[role="dialog"] button:last-child'
            ]
            
            for selector in close_button_selectors:
                try:
                    close_button = await self.page.query_selector(selector)
                    if close_button:
                        await close_button.click()
                        await asyncio.sleep(0.5)
                        return
                except (PlaywrightTimeoutError, PlaywrightError) as e:
                    self.logger.debug(f"셀렉터 {selector} 실패: {str(e)}")
                    continue
            
            await self.page.keyboard.press('Escape')
            await asyncio.sleep(0.5)
                
        except Exception as e:
            self.logger.debug(f"Modal 닫기 실패 (무시됨): {str(e)}")
    
    async def collect_data(self, start_date: Optional[str] = None, end_date: Optional[str] = None):
        """전체 데이터 수집 프로세스"""
        try:
            # 날짜 설정
            if not start_date:
                start_date = datetime.now().strftime("%Y-%m-%d")
            if not end_date:
                end_date = datetime.now().strftime("%Y-%m-%d")
            
            self.logger.info(f"데이터 수집 시작: {start_date} ~ {end_date}")
            
            # 1. 초기화
            await self.initialize()
            
            # 2. 로그인
            if not await self.login():
                raise ValueError("로그인 실패")
            
            # 3. 날짜 범위 설정 및 조회
            await self.set_date_range(start_date, end_date)
            
            # 4. 테이블 데이터 수집
            table_data = await self.collect_table_data()
            
            if not table_data:
                self.logger.warning("수집된 테이블 데이터 없음")
                return
            
            # 5. Scanner Context 수집
            context_data = await self.collect_scanner_context(table_data)
            
            # 6. 데이터 저장
            self.storage_manager.save_table_data(table_data, start_date)
            self.storage_manager.save_context_data(context_data, start_date)
            
            self.logger.info("데이터 수집 및 저장 완료")
            
        except KeyboardInterrupt:
            self.logger.info("사용자에 의해 데이터 수집이 중단되었습니다.")
            raise  # 상위로 전달하여 정리 작업 수행
        except (PlaywrightTimeoutError, PlaywrightError, ValueError) as e:
            self.logger.error(f"데이터 수집 중 오류 발생: {str(e)}")
            raise
            
        finally:
            # 리소스 정리 (항상 실행)
            try:
                await self.close()
            except (PlaywrightTimeoutError, PlaywrightError, asyncio.exceptions.InvalidStateError) as e:
                self.logger.warning(f"리소스 정리 중 오류 발생 (무시됨): {str(e)}")
