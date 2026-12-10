"""Adapter đọc từng nguồn dữ liệu (data giả, context_A, data chính thức) về một schema chung.

Vì sao tách adapter: khi có data chính thức chỉ cần viết thêm một file ở đây,
phần còn lại của pipeline (split, encode, train, rank) không phải sửa.
"""
