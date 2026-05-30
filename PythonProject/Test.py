from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import time


def main():
    options = Options()
    options.add_experimental_option("detach", True)  # 창 닫힘 방지

    # [해결책 1] 주소를 네이버 메인이 아니라 '로그인 화면'으로 바로 지정합니다.
    url = "https://nid.naver.com/nidlogin.login"
    driver = webdriver.Chrome(options=options)
    driver.get(url)

    # [해결책 2] 브라우저가 로그인 창을 띄울 때까지 '2초' 안전하게 기다려줍니다.
    # 컴퓨터가 다음 코드를 실행하는 속도가 브라우저 로딩보다 빨라서 에러가 날 때가 많습니다.
    time.sleep(2)

    # [해결책 3] 에러가 났던 driver.find_element(...) 줄을 완전히 지우고,
    # 네이버 보안망에 안 막히는 전용 코드로 대체합니다.
    my_id = "sinx2233"
    driver.execute_script(f"document.getElementById('id').value = '{my_id}'")

    print("에러 없이 아이디 입력이 완료되었습니다!")


if __name__ == "__main__":
    main()