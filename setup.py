"""
Script setup nhanh cho Room Booking System
"""
import os
import sys
import subprocess

def run_command(cmd, description):
    """Chạy command và hiển thị kết quả"""
    print(f"\n{'='*60}")
    print(f"📌 {description}")
    print(f"{'='*60}")
    
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(result.stdout)
        if result.stderr:
            print(result.stderr)
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Lỗi: {e}")
        if e.stdout:
            print(e.stdout)
        if e.stderr:
            print(e.stderr)
        return False

def check_file_exists(filename):
    """Kiểm tra file có tồn tại không"""
    return os.path.exists(filename)

def main():
    print("""
╔══════════════════════════════════════════════════════════╗
║         ROOM BOOKING SYSTEM - SETUP WIZARD              ║
╚══════════════════════════════════════════════════════════╝
    """)
    
    # Bước 1: Kiểm tra .env
    if not check_file_exists('.env'):
        print("⚠️  File .env không tồn tại!")
        print("📝 Tạo file .env từ .env.example...")
        
        if check_file_exists('.env.example'):
            with open('.env.example', 'r', encoding='utf-8') as f:
                content = f.read()
            
            print("\n📋 Nội dung mặc định:")
            print(content)
            
            response = input("\n❓ Bạn có muốn sử dụng cấu hình mặc định? (y/n): ")
            if response.lower() == 'y':
                with open('.env', 'w', encoding='utf-8') as f:
                    f.write(content)
                print("✅ Đã tạo file .env")
            else:
                print("\n💡 Vui lòng tạo file .env thủ công với nội dung:")
                print(content)
                sys.exit(1)
        else:
            print("❌ Không tìm thấy .env.example")
            sys.exit(1)
    else:
        print("✅ File .env đã tồn tại")
    
    # Bước 2: Cài đặt dependencies
    print("\n" + "="*60)
    response = input("❓ Cài đặt Python dependencies? (y/n): ")
    if response.lower() == 'y':
        if not run_command("pip install -r requirements.txt", "Cài đặt dependencies"):
            print("❌ Không thể cài đặt dependencies")
            sys.exit(1)
    
    # Bước 3: Tạo MySQL database
    print("\n" + "="*60)
    response = input("❓ Tạo MySQL database? (y/n): ")
    if response.lower() == 'y':
        if not run_command("python create_mysql_db.py", "Tạo MySQL database"):
            print("⚠️  Không thể tạo database. Vui lòng kiểm tra MySQL đang chạy.")
            response = input("❓ Tiếp tục? (y/n): ")
            if response.lower() != 'y':
                sys.exit(1)
    
    # Bước 4: Tạo dữ liệu mẫu
    print("\n" + "="*60)
    print("📊 Chọn loại dữ liệu mẫu:")
    print("   1. Đầy đủ (1 admin + 4 users + 9 rooms + 9 bookings)")
    print("   2. Cơ bản (1 admin + 3 rooms)")
    print("   3. Bỏ qua")
    
    choice = input("Chọn (1/2/3): ")
    
    if choice == '1':
        if not run_command("python create_sample_data.py", "Tạo dữ liệu đầy đủ"):
            print("❌ Không thể tạo dữ liệu")
            sys.exit(1)
    elif choice == '2':
        if not run_command("python init_db.py", "Tạo dữ liệu cơ bản"):
            print("❌ Không thể tạo dữ liệu")
            sys.exit(1)
    
    # Bước 5: Kiểm tra kết nối
    print("\n" + "="*60)
    response = input("❓ Kiểm tra kết nối database? (y/n): ")
    if response.lower() == 'y':
        run_command("python check_db.py", "Kiểm tra database")
    
    # Hoàn thành
    print(f"\n{'='*60}")
    print("🎉 SETUP HOÀN TẤT!")
    print(f"{'='*60}")
    print("\n📝 Các bước tiếp theo:")
    print("   1. Chạy server:")
    print("      python -m uvicorn main:app --reload")
    print("\n   2. Mở trình duyệt:")
    print("      http://localhost:8000/static/login.html")
    print("\n   3. Đăng nhập với:")
    print("      Username: admin")
    print("      Password: admin123")
    print("\n   4. API Documentation:")
    print("      http://localhost:8000/docs")
    print(f"\n{'='*60}")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Setup bị hủy bởi người dùng")
        sys.exit(1)
