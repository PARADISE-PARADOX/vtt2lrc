import os
import re
import glob
import shutil

def clean_filename(original_name):
    """清理文件名，移除音频文件扩展名"""
    cleaned_name = re.sub(r'\.(mp3|wav|m4a|flac|aac)$', '', original_name, flags=re.IGNORECASE)
    return cleaned_name

def clean_lrc_filename(original_name):
    """清理LRC文件名，移除音频扩展名"""
    cleaned_name = re.sub(r'\.(mp3|vwav|wav|m4a|flac|aac)(?=\.lrc$)', '', original_name, flags=re.IGNORECASE)
    return cleaned_name

def get_final_lrc_filename(vtt_filename, output_folder):
    """获取最终的LRC文件名（经过清理后的）"""
    cleaned_name = clean_filename(vtt_filename)
    base_name = os.path.splitext(cleaned_name)[0]
    initial_lrc_name = base_name + ".lrc"
    final_lrc_name = clean_lrc_filename(initial_lrc_name)
    return os.path.join(output_folder, final_lrc_name)

def vtt_time_to_lrc_time(vtt_time):
    """将VTT时间格式转换为LRC时间格式"""
    if vtt_time.count(':') == 2:
        hours, minutes, seconds_ms = vtt_time.split(':')
        total_minutes = int(hours) * 60 + int(minutes)
    else:
        minutes, seconds_ms = vtt_time.split(':')
        total_minutes = int(minutes)
    
    seconds, milliseconds = seconds_ms.split('.')
    return f"[{total_minutes:02d}:{seconds}.{milliseconds[:2]}]"

def convert_vtt_to_lrc(vtt_file_path, lrc_file_path):
    """将单个VTT文件转换为LRC文件"""
    try:
        with open(vtt_file_path, 'r', encoding='utf-8') as vtt_file:
            lines = vtt_file.readlines()
        
        lrc_lines = []
        
        for line in lines:
            line = line.strip()
            
            if not line or line.startswith('WEBVTT') or line.startswith('NOTE') or line.startswith('STYLE'):
                continue
            
            time_match = re.match(r'(\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3})\s*-->\s*(\d{2}:\d{2}:\d{2}\.\d{3}|\d{2}:\d{2}\.\d{3})', line)
            if time_match:
                start_time = time_match.group(1)
                lrc_time = vtt_time_to_lrc_time(start_time)
                continue
            
            if line and not line.strip().isdigit():
                if 'lrc_time' in locals():
                    lrc_lines.append(f"{lrc_time}{line}")
                    del lrc_time
        
        with open(lrc_file_path, 'w', encoding='utf-8') as lrc_file:
            lrc_file.write('\n'.join(lrc_lines))
        
        print(f"转换: {os.path.basename(vtt_file_path)} -> {os.path.basename(lrc_file_path)}")
        
    except Exception as e:
        print(f"转换失败 {vtt_file_path}: {str(e)}")

def cleanup_lrc_filenames(folder_path):
    """清理LRC文件名，移除音频扩展名"""
    lrc_files = glob.glob(os.path.join(folder_path, "*.lrc"))
    
    renamed_count = 0
    for lrc_file in lrc_files:
        original_filename = os.path.basename(lrc_file)
        cleaned_name = clean_lrc_filename(original_filename)
        
        if cleaned_name != original_filename:
            new_file_path = os.path.join(folder_path, cleaned_name)
            old_file_path = os.path.join(folder_path, original_filename)
            
            if os.path.exists(new_file_path):
                base, ext = os.path.splitext(cleaned_name)
                counter = 1
                while os.path.exists(new_file_path):
                    new_file_path = os.path.join(folder_path, f"{base}_{counter}{ext}")
                    counter += 1
            
            os.rename(old_file_path, new_file_path)
            renamed_count += 1
    
    return renamed_count

def archive_vtt_files(folder_path, archive_folder_name="vtt_archive"):
    """将VTT文件归档到独立的文件夹中"""
    archive_path = os.path.join(folder_path, archive_folder_name)
    
    if not os.path.exists(archive_path):
        os.makedirs(archive_path)
    
    vtt_files = glob.glob(os.path.join(folder_path, "*.vtt"))
    
    archived_count = 0
    for vtt_file in vtt_files:
        try:
            filename = os.path.basename(vtt_file)
            destination = os.path.join(archive_path, filename)
            
            counter = 1
            base_name, ext = os.path.splitext(filename)
            while os.path.exists(destination):
                destination = os.path.join(archive_path, f"{base_name}_{counter}{ext}")
                counter += 1
            
            shutil.move(vtt_file, destination)
            archived_count += 1
            
        except Exception as e:
            print(f"归档失败 {vtt_file}: {str(e)}")
    
    return archived_count

def batch_convert_vtt_to_lrc(folder_path, output_folder=None, archive_vtt=True):
    """批量转换文件夹中的所有VTT文件为LRC文件"""
    if output_folder is None:
        output_folder = folder_path
    elif not os.path.exists(output_folder):
        os.makedirs(output_folder)
    
    vtt_files = glob.glob(os.path.join(folder_path, "*.vtt"))
    
    if not vtt_files:
        print(f"未找到.vtt文件")
        return
    
    converted_files = []
    skipped_files = []
    
    for vtt_file in vtt_files:
        original_filename = os.path.basename(vtt_file)
        final_lrc_path = get_final_lrc_filename(original_filename, output_folder)
        
        if os.path.exists(final_lrc_path):
            skipped_files.append(vtt_file)
            continue
        
        cleaned_name = clean_filename(original_filename)
        base_name = os.path.splitext(cleaned_name)[0]
        initial_lrc_path = os.path.join(output_folder, base_name + ".lrc")
        
        convert_vtt_to_lrc(vtt_file, initial_lrc_path)
        converted_files.append(vtt_file)
    
    if converted_files:
        cleanup_lrc_filenames(output_folder)
    
    if archive_vtt and converted_files:
        archive_vtt_files(folder_path)
    
    print(f"完成: 转换{len(converted_files)}个, 跳过{len(skipped_files)}个")

if __name__ == "__main__":
    folder_path = input("请输入包含VTT文件的文件夹路径: ").strip()
    
    if not os.path.exists(folder_path):
        print("文件夹不存在！")
    else:
        output_folder = input("请输入输出文件夹路径（留空则使用原文件夹）: ").strip()
        if not output_folder:
            output_folder = None
        
        archive_choice = input("是否归档VTT源文件？(y/n, 默认y): ").strip().lower()
        archive_vtt = archive_choice != 'n'
        
        batch_convert_vtt_to_lrc(folder_path, output_folder, archive_vtt)