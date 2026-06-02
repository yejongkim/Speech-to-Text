"""
JARVIS - 음성 녹음 시스템
화성에서의 생활을 음성으로 기록하는 프로그램
"""

import os
import wave
import datetime
import csv

try:
    import pyaudio
except ImportError:
    pyaudio = None

try:
    import speech_recognition as sr
except ImportError:
    sr = None


class VoiceRecorder:
    """음성 녹음을 관리하는 클래스"""

    def __init__(self, records_dir='records'):
        """
        VoiceRecorder 초기화

        Args:
            records_dir: 녹음 파일을 저장할 디렉토리명
        """
        self.records_dir = records_dir
        self.chunk = 1024 # 한번에 처리하는 데이터 덩어리 
        self.sample_format = pyaudio.paInt16 if pyaudio else None
        self.channels = 1
        self.rate = 44100
        self.audio = pyaudio.PyAudio() if pyaudio else None

        self._create_records_directory()

    def _create_records_directory(self):
        """녹음 파일을 저장할 디렉토리를 생성"""
        if not os.path.exists(self.records_dir):
            os.makedirs(self.records_dir)
            print(f'[INFO] {self.records_dir} 디렉토리를 생성했습니다.')

    def _get_filename(self):
        """
        현재 날짜와 시간을 기반으로 파일명 생성

        Returns:
            str: '년월일-시간분초.wav' 형태의 파일명
        """
        now = datetime.datetime.now()
        filename = now.strftime('%Y%m%d-%H%M%S.wav')
        return os.path.join(self.records_dir, filename)

    def _get_csv_filename(self, wav_filename):
        """
        WAV 파일명과 동일한 CSV 파일 경로 생성

        Args:
            wav_filename: WAV 파일 경로

        Returns:
            str: CSV 파일 경로
        """
        base_name = os.path.splitext(os.path.basename(wav_filename))[0]
        return os.path.join(self.records_dir, f'{base_name}.csv')

    def record(self, duration=5):
        """
        음성을 녹음하는 메서드

        Args:
            duration: 녹음 시간 (초 단위, 기본값: 5초)

        Returns:
            str: 저장된 파일의 경로
        """
        if self.audio is None:
            raise RuntimeError(
                'pyaudio 라이브러리가 필요합니다. '
                '설치 후 다시 시도해주세요.'
            )

        print(f'[INFO] {duration}초 동안 녹음을 시작합니다...')

        stream = self.audio.open(
            format=self.sample_format,
            channels=self.channels,
            rate=self.rate,
            frames_per_buffer=self.chunk,
            input=True
        )

        frames = []

        for i in range(0, int(self.rate / self.chunk * duration)):
            data = stream.read(self.chunk)
            frames.append(data)

        stream.stop_stream()
        stream.close()

        print('[INFO] 녹음이 완료되었습니다.')

        filename = self._get_filename()
        self._save_recording(filename, frames)

        return filename

    def _save_recording(self, filename, frames):
        """
        녹음된 데이터를 WAV 파일로 저장

        Args:
            filename: 저장할 파일명
            frames: 녹음된 오디오 데이터
        """
        if self.audio is None or self.sample_format is None:
            raise RuntimeError('오디오 저장을 위한 pyaudio 초기화에 실패했습니다.')

        wf = wave.open(filename, 'wb')
        wf.setnchannels(self.channels)
        wf.setsampwidth(self.audio.get_sample_size(self.sample_format))
        wf.setframerate(self.rate)
        wf.writeframes(b''.join(frames))
        wf.close()

        print(f'[INFO] 파일이 저장되었습니다: {filename}')

    def list_recordings(self, start_date=None, end_date=None):
        """
        특정 날짜 범위의 녹음 파일 목록을 반환 (보너스 과제)

        Args:
            start_date: 시작 날짜 (YYYYMMDD 형식의 문자열)
            end_date: 종료 날짜 (YYYYMMDD 형식의 문자열)

        Returns:
            list: 파일명 리스트
        """
        if not os.path.exists(self.records_dir):
            print('[WARNING] records 디렉토리가 존재하지 않습니다.')
            return []

        all_files = os.listdir(self.records_dir)
        wav_files = [f for f in all_files if f.endswith('.wav')]

        if start_date is None and end_date is None:
            return sorted(wav_files)

        filtered_files = []
        for filename in wav_files:
            file_date = filename.split('-')[0]

            include_file = True
            if start_date and file_date < start_date:
                include_file = False
            if end_date and file_date > end_date:
                include_file = False

            if include_file:
                filtered_files.append(filename)

        return sorted(filtered_files)

    def transcribe_recording(self, wav_filename):
        """
        단일 WAV 파일을 STT로 텍스트 변환 후 CSV 저장

        Args:
            wav_filename: WAV 파일명 또는 경로

        Returns:
            tuple: (csv 파일 경로, 인식 텍스트)
        """
        if sr is None:
            raise RuntimeError(
                'speech_recognition 라이브러리가 필요합니다. '
                '설치 후 다시 시도해주세요.'
            )

        if os.path.isabs(wav_filename):
            wav_path = wav_filename
        else:
            wav_path = os.path.join(self.records_dir, wav_filename)

        if not os.path.exists(wav_path):
            raise FileNotFoundError(f'파일이 존재하지 않습니다: {wav_path}')

        recognizer = sr.Recognizer()
        with sr.AudioFile(wav_path) as source:
            audio_data = recognizer.record(source)

        try:
            text = recognizer.recognize_google(audio_data, language='ko-KR')
        except sr.UnknownValueError:
            text = '(인식 결과 없음)'
        except sr.RequestError as e:
            raise RuntimeError(f'STT 서비스 오류: {e}') from e

        csv_path = self._save_stt_csv(wav_path, text)
        return csv_path, text

    def _save_stt_csv(self, wav_path, text):
        """
        STT 인식 결과를 CSV 파일로 저장

        Args:
            wav_path: 원본 WAV 파일 경로
            text: 인식된 텍스트

        Returns:
            str: 저장된 CSV 파일 경로
        """
        csv_path = self._get_csv_filename(wav_path)

        with open(csv_path, 'w', encoding='utf-8-sig', newline='') as csv_file:
            writer = csv.writer(csv_file)
            writer.writerow(['음성 파일내에서의 시간', '인식된 텍스트'])
            writer.writerow(['00:00:00', text])

        return csv_path

    def transcribe_recordings(self, start_date=None, end_date=None):
        """
        녹음 파일 목록을 불러와 STT 수행 및 CSV 저장

        Args:
            start_date: 시작 날짜 (YYYYMMDD 형식의 문자열)
            end_date: 종료 날짜 (YYYYMMDD 형식의 문자열)

        Returns:
            list: (wav 파일명, csv 파일명, 텍스트) 결과 목록
        """
        wav_files = self.list_recordings(start_date, end_date)
        results = []

        for wav_file in wav_files:
            try:
                csv_path, text = self.transcribe_recording(wav_file)
                results.append((wav_file, os.path.basename(csv_path), text))
            except Exception as e:
                results.append((wav_file, None, f'오류 발생: {e}'))

        return results

    def search_keyword_in_csv(self, keyword):
        """
        저장된 CSV 파일들에서 특정 키워드를 검색

        Args:
            keyword: 검색할 키워드

        Returns:
            list: (csv 파일명, 시간, 인식 텍스트) 검색 결과
        """
        if not keyword:
            return []

        if not os.path.exists(self.records_dir):
            return []

        csv_files = sorted(
            [name for name in os.listdir(self.records_dir) if name.endswith('.csv')]
        )

        matched_rows = []
        for csv_name in csv_files:
            csv_path = os.path.join(self.records_dir, csv_name)
            with open(csv_path, 'r', encoding='utf-8-sig', newline='') as csv_file:
                reader = csv.DictReader(csv_file)
                for row in reader:
                    recognized_text = row.get('인식된 텍스트', '')
                    if keyword in recognized_text:
                        time_text = row.get('음성 파일내에서의 시간', '')
                        matched_rows.append((csv_name, time_text, recognized_text))

        return matched_rows

    def close(self):
        """PyAudio 종료"""
        if self.audio is not None:
            self.audio.terminate()


def show_menu():
    """메뉴를 출력하는 함수"""
    print('\n' + '=' * 50)
    print('JARVIS - 음성 녹음 시스템')
    print('=' * 50)
    print('1. 음성 녹음')
    print('2. 녹음 파일 목록 보기')
    print('3. 특정 날짜 범위 녹음 파일 보기')
    print('4. 녹음 파일 STT 변환 및 CSV 저장')
    print('5. CSV 키워드 검색 (보너스)')
    print('6. 종료')
    print('=' * 50)


def main():
    """메인 함수"""
    recorder = VoiceRecorder()

    try:
        while True:
            show_menu()
            choice = input('선택하세요: ').strip()

            if choice == '1':
                try:
                    duration = input('녹음 시간을 입력하세요 (초, 기본값: 5): ').strip()
                    duration = int(duration) if duration else 5
                    recorder.record(duration)
                except ValueError:
                    print('[ERROR] 올바른 숫자를 입력해주세요.')
                except Exception as e:
                    print(f'[ERROR] 녹음 중 오류가 발생했습니다: {e}')

            elif choice == '2':
                files = recorder.list_recordings()
                if files:
                    print(f'\n총 {len(files)}개의 녹음 파일이 있습니다:')
                    for idx, filename in enumerate(files, 1):
                        print(f'  {idx}. {filename}')
                else:
                    print('\n[INFO] 녹음 파일이 없습니다.')

            elif choice == '3':
                print('\n날짜 형식: YYYYMMDD (예: 20260526)')
                start_date = input('시작 날짜 (Enter: 처음부터): ').strip()
                end_date = input('종료 날짜 (Enter: 끝까지): ').strip()

                start_date = start_date if start_date else None
                end_date = end_date if end_date else None

                files = recorder.list_recordings(start_date, end_date)
                if files:
                    print(f'\n총 {len(files)}개의 녹음 파일이 있습니다:')
                    for idx, filename in enumerate(files, 1):
                        print(f'  {idx}. {filename}')
                else:
                    print('\n[INFO] 해당 날짜 범위에 녹음 파일이 없습니다.')

            elif choice == '4':
                print('\n날짜 형식: YYYYMMDD (예: 20260526)')
                start_date = input('시작 날짜 (Enter: 처음부터): ').strip()
                end_date = input('종료 날짜 (Enter: 끝까지): ').strip()

                start_date = start_date if start_date else None
                end_date = end_date if end_date else None

                try:
                    stt_results = recorder.transcribe_recordings(start_date, end_date)
                    if stt_results:
                        print(f'\n총 {len(stt_results)}개 파일 처리 결과:')
                        for wav_name, csv_name, text in stt_results:
                            print(f'- WAV: {wav_name}')
                            if csv_name:
                                print(f'  CSV: {csv_name}')
                                print(f'  TEXT: {text}')
                            else:
                                print(f'  ERROR: {text}')
                    else:
                        print('\n[INFO] 변환할 녹음 파일이 없습니다.')
                except RuntimeError as e:
                    print(f'[ERROR] {e}')

            elif choice == '5':
                keyword = input('검색할 키워드를 입력하세요: ').strip()
                if not keyword:
                    print('[ERROR] 키워드를 입력해주세요.')
                    continue

                matches = recorder.search_keyword_in_csv(keyword)
                if matches:
                    print(f'\n총 {len(matches)}건 검색되었습니다:')
                    for csv_name, time_text, recognized_text in matches:
                        print(f'- 파일: {csv_name}')
                        print(f'  시간: {time_text}')
                        print(f'  내용: {recognized_text}')
                else:
                    print('\n[INFO] 검색 결과가 없습니다.')

            elif choice == '6':
                print('\n[INFO] 프로그램을 종료합니다.')
                break

            else:
                print('\n[ERROR] 올바른 메뉴를 선택해주세요.')

    except KeyboardInterrupt:
        print('\n\n[INFO] 사용자에 의해 프로그램이 중단되었습니다.')
    finally:
        recorder.close()


if __name__ == '__main__':
    main()
