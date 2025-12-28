#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
서울시립미술관 소장품 정보를 옵시디언 마크다운 노트로 변환하는 스크립트
JSON 데이터를 읽어서 각 소장품, 부문, 작가 정보를 별도의 마크다운 파일로 생성
"""

import json
import os
import re
from collections import defaultdict

def clean_filename(name):
    """
    파일명으로 사용할 수 없는 문자를 제거하고 정리하는 함수
    """
    # 따옴표 제거 (작품명에서 따옴표가 있는 경우)
    cleaned = name.replace('"', '').replace("'", '')
    # 파일명에 사용할 수 없는 문자들을 언더스코어로 대체
    cleaned = re.sub(r'[<>:"/\\|?*]', '_', cleaned)
    # 연속된 공백을 하나로 줄이고, 앞뒤 공백 제거
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    # 연속된 언더스코어를 하나로 줄이기
    cleaned = re.sub(r'_{2,}', '_', cleaned)
    # 앞뒤 언더스코어 제거
    cleaned = cleaned.strip('_')
    # 파일명이 너무 길면 자르기 (최대 100자)
    if len(cleaned) > 100:
        cleaned = cleaned[:97] + "..."
    return cleaned

def create_artwork_note(artwork_data, index):
    """
    개별 소장품 정보를 마크다운 형식으로 변환하는 함수 (간소화 버전)
    """
    # 작품명을 기반으로 파일명 생성 (번호 포함)
    korean_name = artwork_data.get('prdct_nm_korean', f'작품_{index+1}')
    filename = f"{index+1:03d}_{clean_filename(korean_name)}.md"
    
    # 작가명과 부문명을 링크로 처리
    artist_name = artwork_data.get('writr_nm', '')
    genre_name = artwork_data.get('prdct_cl_nm', '')
    
    # 작품명 정리 (이미지 alt 텍스트용)
    display_name = artwork_data.get('prdct_nm_korean', '제목 없음')
    main_image_url = artwork_data.get('main_image', '')
    
    # 마크다운 내용 생성 (속성값 + 이미지 포함)
    content = f"""---
부문: "[[{genre_name}]]"
작품명(국문): "{artwork_data.get('prdct_nm_korean', '')}"
작품명(영문): "{artwork_data.get('prdct_nm_eng', '')}"
작가명: "[[{artist_name}]]"
제작년도: {artwork_data.get('mnfct_year', '')}
수집연도: {artwork_data.get('manage_no_year', '')}
작품규격: "{artwork_data.get('prdct_stndrd', '')}"
재료기법: "{artwork_data.get('matrl_technic', '')}"
메인이미지: "{artwork_data.get('main_image', '')}"
썸네일이미지: "{artwork_data.get('thumb_image', '')}"
---

![{display_name}]({main_image_url})
"""
    
    return filename, content

def create_genre_note(genre_name, artworks, all_artworks):
    """
    부문(장르) 정보를 마크다운 형식으로 변환하는 함수 (간소화 버전)
    """
    filename = f"{clean_filename(genre_name)}.md"
    
    # 해당 부문의 작품 목록을 링크로 생성
    artwork_links = []
    artist_links = set()
    years = []
    
    for artwork in artworks:
        korean_name = artwork.get('prdct_nm_korean', '제목 없음')
        artist_name = artwork.get('writr_nm', '작가 미상')
        year = artwork.get('mnfct_year', '')
        
        # 전체 작품 리스트에서 이 작품의 인덱스 찾기
        artwork_index = None
        for i, all_artwork in enumerate(all_artworks):
            if (all_artwork.get('prdct_nm_korean') == korean_name and 
                all_artwork.get('writr_nm') == artist_name):
                artwork_index = i + 1  # 1부터 시작
                break
        
        # 작품 파일명 생성 (번호 포함)
        clean_korean_name = clean_filename(korean_name)
        if artwork_index:
            artwork_filename = f"{artwork_index:03d}_{clean_korean_name}"
        else:
            artwork_filename = clean_korean_name
            
        artwork_links.append(f"[[{artwork_filename}]]")
        artist_links.add(f"[[{artist_name}]]")
        
        if year.isdigit():
            years.append(int(year))
    
    content = f"""---
부문명: "{genre_name}"
작품수: {len(artworks)}
작품목록: [{', '.join([f'"{link}"' for link in artwork_links])}]
관련작가: [{', '.join([f'"{link}"' for link in sorted(artist_links)])}]
연도범위: "{min(years) if years else ''} - {max(years) if years else ''}"
---
"""
    
    return filename, content

def create_artist_note(artist_name, artworks, all_artworks):
    """
    작가 정보를 마크다운 형식으로 변환하는 함수 (간소화 버전)
    """
    filename = f"{clean_filename(artist_name)}.md"
    
    # 해당 작가의 작품과 장르 정보 수집
    artwork_links = []
    genre_links = set()
    years = []
    
    for artwork in artworks:
        korean_name = artwork.get('prdct_nm_korean', '제목 없음')
        genre = artwork.get('prdct_cl_nm', '부문 미상')
        year = artwork.get('mnfct_year', '')
        
        # 전체 작품 리스트에서 이 작품의 인덱스 찾기
        artwork_index = None
        for i, all_artwork in enumerate(all_artworks):
            if (all_artwork.get('prdct_nm_korean') == korean_name and 
                all_artwork.get('writr_nm') == artist_name):
                artwork_index = i + 1  # 1부터 시작
                break
        
        # 작품 파일명 생성 (번호 포함)
        clean_korean_name = clean_filename(korean_name)
        if artwork_index:
            artwork_filename = f"{artwork_index:03d}_{clean_korean_name}"
        else:
            artwork_filename = clean_korean_name
            
        artwork_links.append(f'  - "[[{artwork_filename}]]"')
        genre_links.add(f'"[[{genre}]]"')
        
        if year.isdigit():
            years.append(int(year))
    
    # 작품목록을 세로 형태로 정리
    artwork_list = "\n".join(artwork_links) if artwork_links else ""
    
    content = f"""---
작가명: "{artist_name}"
작품수: {len(artworks)}
작품목록:
{artwork_list}
활동분야: [{', '.join(sorted(genre_links))}]
활동기간: "{min(years) if years else ''} - {max(years) if years else ''}"
---
"""
    
    return filename, content

def main():
    """
    메인 실행 함수
    """
    # JSON 파일 읽기
    with open('서울시립미술관 소장품 정보.json', 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    artworks = data['DATA']
    
    # 출력 디렉토리 생성
    output_dir = 'obsidian_notes'
    os.makedirs(output_dir, exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'artworks'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'genres'), exist_ok=True)
    os.makedirs(os.path.join(output_dir, 'artists'), exist_ok=True)
    
    print(f"총 {len(artworks)}개의 소장품 데이터를 처리합니다.")
    print("상위 200개 소장품을 마크다운으로 변환중...")
    
    # 상위 200개 소장품 처리 (1번~200번)
    top_200_artworks = artworks[:200]
    
    # 부문별, 작가별 데이터 수집
    genres_data = defaultdict(list)
    artists_data = defaultdict(list)
    
    # 1. 개별 소장품 노트 생성
    for i, artwork in enumerate(top_200_artworks):
        filename, content = create_artwork_note(artwork, i)
        
        # 파일 저장
        filepath = os.path.join(output_dir, 'artworks', filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        
        # 부문별, 작가별 데이터 수집
        genre = artwork.get('prdct_cl_nm', '부문 미상')
        artist = artwork.get('writr_nm', '작가 미상')
        
        genres_data[genre].append(artwork)
        artists_data[artist].append(artwork)
    
    print(f"✓ {len(top_200_artworks)}개의 소장품 노트 생성 완료")
    
    # 2. 부문(장르) 노트 생성
    print("부문별 노트 생성중...")
    for genre_name, genre_artworks in genres_data.items():
        filename, content = create_genre_note(genre_name, genre_artworks, top_200_artworks)
        filepath = os.path.join(output_dir, 'genres', filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    print(f"✓ {len(genres_data)}개의 부문 노트 생성 완료")
    
    # 3. 작가 노트 생성
    print("작가별 노트 생성중...")
    for artist_name, artist_artworks in artists_data.items():
        filename, content = create_artist_note(artist_name, artist_artworks, top_200_artworks)
        filepath = os.path.join(output_dir, 'artists', filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
    
    print(f"✓ {len(artists_data)}개의 작가 노트 생성 완료")
    
    # 4. 각 폴더별 인덱스 파일 생성
    print("폴더별 인덱스 노트 생성중...")
    
    # 4-1. 소장품 폴더 인덱스
    artworks_index_content = f"""---
title: "소장품 인덱스"
total_artworks: {len(top_200_artworks)}
---

# 소장품 목록

## 전체 소장품 ({len(top_200_artworks)}개)

"""
    
    for i, artwork in enumerate(top_200_artworks):
        korean_name = artwork.get('prdct_nm_korean', '제목 없음')
        artist_name = artwork.get('writr_nm', '작가 미상')
        year = artwork.get('mnfct_year', '')
        clean_korean_name = clean_filename(korean_name)
        artwork_filename = f"{i+1:03d}_{clean_korean_name}"
        
        artworks_index_content += f"- [[{artwork_filename}]] - {artist_name} ({year})\n"
    
    artworks_index_path = os.path.join(output_dir, 'artworks', '00_소장품_인덱스.md')
    with open(artworks_index_path, 'w', encoding='utf-8') as f:
        f.write(artworks_index_content)
    
    # 4-2. 작가 폴더 인덱스
    artists_index_content = f"""---
title: "작가 인덱스"
total_artists: {len(artists_data)}
---

# 작가 목록

## 전체 작가 ({len(artists_data)}명)

"""
    
    for artist_name, artist_artworks in sorted(artists_data.items()):
        artists_index_content += f"- [[{artist_name}]] ({len(artist_artworks)}개 작품)\n"
    
    artists_index_path = os.path.join(output_dir, 'artists', '00_작가_인덱스.md')
    with open(artists_index_path, 'w', encoding='utf-8') as f:
        f.write(artists_index_content)
    
    # 4-3. 부문 폴더 인덱스
    genres_index_content = f"""---
title: "부문 인덱스"
total_genres: {len(genres_data)}
---

# 부문 목록

## 전체 부문 ({len(genres_data)}개)

"""
    
    for genre_name, genre_artworks in sorted(genres_data.items()):
        genres_index_content += f"- [[{genre_name}]] ({len(genre_artworks)}개 작품)\n"
    
    genres_index_path = os.path.join(output_dir, 'genres', '00_부문_인덱스.md')
    with open(genres_index_path, 'w', encoding='utf-8') as f:
        f.write(genres_index_content)
    
    print("✓ 폴더별 인덱스 노트 생성 완료")
    
    print(f"\n🎉 모든 작업이 완료되었습니다!")
    print(f"📁 출력 디렉토리: {output_dir}/")
    print(f"   ├── artworks/     : {len(top_200_artworks)}개의 소장품 노트 + 인덱스")
    print(f"   ├── genres/       : {len(genres_data)}개의 부문 노트 + 인덱스") 
    print(f"   └── artists/      : {len(artists_data)}개의 작가 노트 + 인덱스")

if __name__ == "__main__":
    main()
