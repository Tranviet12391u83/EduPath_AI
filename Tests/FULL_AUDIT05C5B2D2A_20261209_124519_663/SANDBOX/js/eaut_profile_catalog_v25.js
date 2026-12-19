
/* EDUPATH_PROFILE_CATALOG_V25 */
/* FULL AUDIT 05.B.2 */
(function () {
    "use strict";

    const DATA = [
  {
    "id": "IT",
    "code": "EAUT001",
    "name": "Công nghệ thông tin",
    "sqliteName": "Công nghệ thông tin",
    "group": "IT",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": true,
    "engine": "LEGACY",
    "skills": [
      {
        "id": "IT01",
        "name": "Nền tảng lập trình",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT02",
        "name": "Lập trình hướng đối tượng",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT03",
        "name": "Cấu trúc dữ liệu và giải thuật",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT04",
        "name": "Cơ sở dữ liệu và SQL",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT05",
        "name": "Phát triển ứng dụng Web",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT06",
        "name": "Mạng máy tính",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT07",
        "name": "Hệ điều hành và hệ thống",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT08",
        "name": "Công nghệ phần mềm và Git",
        "min": 1,
        "max": 5
      },
      {
        "id": "IT09",
        "name": "Dữ liệu và trí tuệ nhân tạo",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "THERMAL",
    "code": "EAUT004",
    "name": "Công nghệ Kỹ thuật Nhiệt (Nhiệt - Điện lạnh)",
    "sqliteName": "Công nghệ Kỹ thuật Nhiệt",
    "group": "ENGINEERING",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": true,
    "engine": "LEGACY",
    "skills": [
      {
        "id": "T01",
        "name": "Nhiệt động lực học",
        "min": 1,
        "max": 5
      },
      {
        "id": "T02",
        "name": "Truyền nhiệt",
        "min": 1,
        "max": 5
      },
      {
        "id": "T03",
        "name": "Cơ học chất lưu",
        "min": 1,
        "max": 5
      },
      {
        "id": "T04",
        "name": "Chu trình lạnh",
        "min": 1,
        "max": 5
      },
      {
        "id": "T05",
        "name": "Điều hòa không khí",
        "min": 1,
        "max": 5
      },
      {
        "id": "T06",
        "name": "Thiết bị trao đổi nhiệt",
        "min": 1,
        "max": 5
      },
      {
        "id": "T07",
        "name": "Đọc bản vẽ kỹ thuật",
        "min": 1,
        "max": 5
      },
      {
        "id": "T08",
        "name": "Vận hành thiết bị lạnh",
        "min": 1,
        "max": 5
      },
      {
        "id": "T09",
        "name": "An toàn kỹ thuật",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "MECH",
    "code": "EAUT002",
    "name": "Công nghệ Chế tạo máy",
    "sqliteName": "Công nghệ Chế tạo máy",
    "group": "ENGINEERING",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "MECH01",
        "name": "Vẽ kỹ thuật cơ khí",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH02",
        "name": "Cơ học kỹ thuật",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH03",
        "name": "Vật liệu cơ khí",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH04",
        "name": "Gia công cơ khí",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH05",
        "name": "Công nghệ CNC",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH06",
        "name": "CAD/CAM",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH07",
        "name": "Đo lường cơ khí",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH08",
        "name": "Thiết kế chi tiết máy",
        "min": 1,
        "max": 5
      },
      {
        "id": "MECH09",
        "name": "An toàn sản xuất",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "AUTO",
    "code": "EAUT003",
    "name": "Công nghệ Kỹ thuật Ô tô",
    "sqliteName": "Công nghệ Kỹ thuật Ô tô",
    "group": "ENGINEERING",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "AUTO01",
        "name": "Cấu tạo ô tô",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO02",
        "name": "Động cơ ô tô",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO03",
        "name": "Hệ thống truyền lực",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO04",
        "name": "Điện và điện tử ô tô",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO05",
        "name": "Chẩn đoán kỹ thuật",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO06",
        "name": "Bảo dưỡng ô tô",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO07",
        "name": "Hệ thống điều khiển ô tô",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO08",
        "name": "Công nghệ ô tô điện",
        "min": 1,
        "max": 5
      },
      {
        "id": "AUTO09",
        "name": "An toàn kỹ thuật",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "CONTROL",
    "code": "EAUT005",
    "name": "Công nghệ Kỹ thuật Điều khiển - Tự động hóa",
    "sqliteName": "Công nghệ Kỹ thuật Điều khiển - Tự động hóa",
    "group": "ENGINEERING",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "CONTROL01",
        "name": "Lý thuyết điều khiển",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL02",
        "name": "Cảm biến công nghiệp",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL03",
        "name": "PLC",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL04",
        "name": "Hệ thống SCADA",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL05",
        "name": "Điều khiển tự động",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL06",
        "name": "Vi điều khiển",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL07",
        "name": "Mạng truyền thông công nghiệp",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL08",
        "name": "Robot công nghiệp",
        "min": 1,
        "max": 5
      },
      {
        "id": "CONTROL09",
        "name": "An toàn tự động hóa",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "ELECTRIC",
    "code": "EAUT006",
    "name": "Công nghệ Kỹ thuật Điện - Điện tử",
    "sqliteName": "Công nghệ Kỹ thuật Điện - Điện tử",
    "group": "ENGINEERING",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "ELECTRIC01",
        "name": "Mạch điện",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC02",
        "name": "Điện tử tương tự",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC03",
        "name": "Điện tử số",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC04",
        "name": "Máy điện",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC05",
        "name": "Hệ thống cung cấp điện",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC06",
        "name": "Vi điều khiển",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC07",
        "name": "Thiết kế mạch điện",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC08",
        "name": "Đo lường điện",
        "min": 1,
        "max": 5
      },
      {
        "id": "ELECTRIC09",
        "name": "An toàn điện",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "CIVIL",
    "code": "EAUT007",
    "name": "Kỹ thuật Xây dựng",
    "sqliteName": "Kỹ thuật Xây dựng",
    "group": "ENGINEERING",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "CIVIL01",
        "name": "Cơ học kết cấu",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL02",
        "name": "Vật liệu xây dựng",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL03",
        "name": "Trắc địa",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL04",
        "name": "Kết cấu bê tông cốt thép",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL05",
        "name": "Nền móng",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL06",
        "name": "Đọc bản vẽ xây dựng",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL07",
        "name": "Dự toán công trình",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL08",
        "name": "Quản lý thi công",
        "min": 1,
        "max": 5
      },
      {
        "id": "CIVIL09",
        "name": "An toàn xây dựng",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "FOOD",
    "code": "EAUT008",
    "name": "Công nghệ Thực phẩm",
    "sqliteName": "Công nghệ Thực phẩm",
    "group": "FOOD",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "FOOD01",
        "name": "Hóa học thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD02",
        "name": "Vi sinh thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD03",
        "name": "Công nghệ chế biến",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD04",
        "name": "Bảo quản thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD05",
        "name": "Kiểm nghiệm thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD06",
        "name": "HACCP",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD07",
        "name": "Quản lý chất lượng",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD08",
        "name": "Phát triển sản phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD09",
        "name": "An toàn thực phẩm",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "FOOD_BUSINESS",
    "code": "EAUT009",
    "name": "Chuyên ngành Công nghệ & Kinh doanh Thực phẩm",
    "sqliteName": "Công nghệ và Kinh doanh Thực phẩm",
    "group": "FOOD",
    "programType": "specialization",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "FOOD_BUSINESS01",
        "name": "Công nghệ chế biến",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS02",
        "name": "Quản lý chất lượng",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS03",
        "name": "Phát triển sản phẩm thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS04",
        "name": "Nghiên cứu thị trường",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS05",
        "name": "Marketing thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS06",
        "name": "Quản lý chuỗi cung ứng",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS07",
        "name": "Phân tích chi phí",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS08",
        "name": "Kinh doanh thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_BUSINESS09",
        "name": "An toàn thực phẩm",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "FOOD_NUTRITION",
    "code": "EAUT010",
    "name": "Chuyên ngành Khoa học Thực phẩm & Dinh dưỡng",
    "sqliteName": "Khoa học Thực phẩm và Dinh dưỡng",
    "group": "FOOD",
    "programType": "specialization",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "FOOD_NUTRITION01",
        "name": "Hóa sinh dinh dưỡng",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION02",
        "name": "Sinh lý dinh dưỡng",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION03",
        "name": "Thành phần thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION04",
        "name": "Đánh giá khẩu phần",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION05",
        "name": "Vi sinh thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION06",
        "name": "Dinh dưỡng cộng đồng",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION07",
        "name": "Kiểm nghiệm thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION08",
        "name": "An toàn thực phẩm",
        "min": 1,
        "max": 5
      },
      {
        "id": "FOOD_NUTRITION09",
        "name": "Nghiên cứu khoa học dinh dưỡng",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "BUSINESS",
    "code": "EAUT011",
    "name": "Quản trị Kinh doanh",
    "sqliteName": "Quản trị Kinh doanh",
    "group": "BUSINESS",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "BUSINESS01",
        "name": "Quản trị học",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS02",
        "name": "Marketing căn bản",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS03",
        "name": "Quản trị nhân lực",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS04",
        "name": "Quản trị tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS05",
        "name": "Quản trị chiến lược",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS06",
        "name": "Quản trị vận hành",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS07",
        "name": "Phân tích kinh doanh",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS08",
        "name": "Quản lý dự án",
        "min": 1,
        "max": 5
      },
      {
        "id": "BUSINESS09",
        "name": "Khởi nghiệp",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "MARKETING",
    "code": "EAUT012",
    "name": "Chuyên ngành Marketing",
    "sqliteName": "Marketing",
    "group": "BUSINESS",
    "programType": "specialization",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "MARKETING01",
        "name": "Nghiên cứu thị trường",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING02",
        "name": "Hành vi khách hàng",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING03",
        "name": "Marketing số",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING04",
        "name": "SEO",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING05",
        "name": "Quảng cáo trực tuyến",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING06",
        "name": "Xây dựng thương hiệu",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING07",
        "name": "Content Marketing",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING08",
        "name": "Phân tích dữ liệu Marketing",
        "min": 1,
        "max": 5
      },
      {
        "id": "MARKETING09",
        "name": "Quản lý chiến dịch",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "BANKING",
    "code": "EAUT013",
    "name": "Tài chính Ngân hàng",
    "sqliteName": "Tài chính Ngân hàng",
    "group": "BUSINESS",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "BANKING01",
        "name": "Nguyên lý tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING02",
        "name": "Nghiệp vụ ngân hàng",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING03",
        "name": "Phân tích tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING04",
        "name": "Tín dụng ngân hàng",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING05",
        "name": "Quản trị rủi ro",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING06",
        "name": "Thị trường tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING07",
        "name": "Thanh toán quốc tế",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING08",
        "name": "Công nghệ tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "BANKING09",
        "name": "Đạo đức nghề nghiệp",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "ACCOUNTING",
    "code": "EAUT014",
    "name": "Kế toán",
    "sqliteName": "Kế toán",
    "group": "BUSINESS",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "ACCOUNTING01",
        "name": "Nguyên lý kế toán",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING02",
        "name": "Kế toán tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING03",
        "name": "Kế toán quản trị",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING04",
        "name": "Kế toán thuế",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING05",
        "name": "Kiểm toán",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING06",
        "name": "Báo cáo tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING07",
        "name": "Phần mềm kế toán",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING08",
        "name": "Phân tích tài chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "ACCOUNTING09",
        "name": "Chuẩn mực kế toán",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "LAW",
    "code": "EAUT015",
    "name": "Luật",
    "sqliteName": "Luật",
    "group": "LAW",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "LAW01",
        "name": "Lý luận nhà nước và pháp luật",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW02",
        "name": "Luật hiến pháp",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW03",
        "name": "Luật dân sự",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW04",
        "name": "Luật hình sự",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW05",
        "name": "Luật thương mại",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW06",
        "name": "Luật hành chính",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW07",
        "name": "Tố tụng",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW08",
        "name": "Nghiên cứu văn bản pháp luật",
        "min": 1,
        "max": 5
      },
      {
        "id": "LAW09",
        "name": "Kỹ năng tư vấn pháp lý",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "ENGLISH",
    "code": "EAUT016",
    "name": "Ngôn ngữ Anh",
    "sqliteName": "Ngôn ngữ Anh",
    "group": "LANGUAGE",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "ENGLISH01",
        "name": "Ngữ âm tiếng Anh",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH02",
        "name": "Ngữ pháp tiếng Anh",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH03",
        "name": "Nghe hiểu",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH04",
        "name": "Nói tiếng Anh",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH05",
        "name": "Đọc hiểu",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH06",
        "name": "Viết tiếng Anh",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH07",
        "name": "Biên dịch",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH08",
        "name": "Phiên dịch",
        "min": 1,
        "max": 5
      },
      {
        "id": "ENGLISH09",
        "name": "Giao tiếp liên văn hóa",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "HOTEL",
    "code": "EAUT017",
    "name": "Quản trị Khách sạn",
    "sqliteName": "Quản trị Khách sạn",
    "group": "TOURISM",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "HOTEL01",
        "name": "Nghiệp vụ lễ tân",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL02",
        "name": "Nghiệp vụ buồng phòng",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL03",
        "name": "Quản trị nhà hàng",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL04",
        "name": "Quản trị khách sạn",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL05",
        "name": "Chăm sóc khách hàng",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL06",
        "name": "Quản trị nhân sự",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL07",
        "name": "Quản trị doanh thu",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL08",
        "name": "Marketing khách sạn",
        "min": 1,
        "max": 5
      },
      {
        "id": "HOTEL09",
        "name": "An toàn và chất lượng dịch vụ",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "TOURISM",
    "code": "EAUT018",
    "name": "Quản trị Dịch vụ Du lịch & Lữ hành",
    "sqliteName": "Quản trị Dịch vụ Du lịch và Lữ hành",
    "group": "TOURISM",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "TOURISM01",
        "name": "Địa lý du lịch",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM02",
        "name": "Tuyến điểm du lịch",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM03",
        "name": "Thiết kế chương trình du lịch",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM04",
        "name": "Điều hành tour",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM05",
        "name": "Hướng dẫn du lịch",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM06",
        "name": "Marketing du lịch",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM07",
        "name": "Quản trị lữ hành",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM08",
        "name": "Chăm sóc khách hàng",
        "min": 1,
        "max": 5
      },
      {
        "id": "TOURISM09",
        "name": "Du lịch bền vững",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "PHARMACY",
    "code": "EAUT019",
    "name": "Dược học",
    "sqliteName": "Dược học",
    "group": "HEALTH",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "PHARMACY01",
        "name": "Hóa dược",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY02",
        "name": "Dược lý học",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY03",
        "name": "Dược liệu",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY04",
        "name": "Bào chế",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY05",
        "name": "Kiểm nghiệm thuốc",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY06",
        "name": "Dược lâm sàng",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY07",
        "name": "Quản lý dược",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY08",
        "name": "Thông tin thuốc",
        "min": 1,
        "max": 5
      },
      {
        "id": "PHARMACY09",
        "name": "Đạo đức và an toàn nghề dược",
        "min": 1,
        "max": 5
      }
    ]
  },
  {
    "id": "NURSING",
    "code": "EAUT020",
    "name": "Điều dưỡng",
    "sqliteName": "Điều dưỡng",
    "group": "HEALTH",
    "programType": "major",
    "active": true,
    "profileSupported": true,
    "roadmapSupported": true,
    "legacyAISupported": false,
    "engine": "MULTI_MAJOR",
    "skills": [
      {
        "id": "NURSING01",
        "name": "Giải phẫu sinh lý",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING02",
        "name": "Điều dưỡng cơ bản",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING03",
        "name": "Kiểm soát nhiễm khuẩn",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING04",
        "name": "Chăm sóc người bệnh",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING05",
        "name": "Dược lý cơ bản",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING06",
        "name": "Giao tiếp điều dưỡng",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING07",
        "name": "Đánh giá tình trạng người bệnh",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING08",
        "name": "Quản lý chăm sóc",
        "min": 1,
        "max": 5
      },
      {
        "id": "NURSING09",
        "name": "Đạo đức điều dưỡng",
        "min": 1,
        "max": 5
      }
    ]
  }
];

    const copy = value =>
        JSON.parse(JSON.stringify(value));

    const normalize = value =>
        String(value ?? "").trim().toUpperCase();

    function find(value) {
        const key = normalize(value);

        return DATA.find(item =>
            normalize(item.id) === key ||
            normalize(item.code) === key ||
            normalize(item.name) === key ||
            normalize(item.sqliteName) === key
        ) || null;
    }

    function getMajor(value) {
        const item = find(value);
        return item ? copy(item) : null;
    }

    function getMajors() {
        return copy(DATA);
    }

    function getMajorId(value) {
        return find(value)?.id ?? null;
    }

    function getProgramCode(value) {
        return find(value)?.code ?? null;
    }

    function getSkills(value) {
        const item = find(value);
        return item ? copy(item.skills) : [];
    }

    function isSupported(value) {
        return find(value)?.profileSupported === true;
    }

    function getStatus() {
        return {
            version: "25.02.AUDIT05B2",
            ready: true,
            total: DATA.length,
            profileSupported: DATA.filter(
                m => m.profileSupported
            ).length,
            roadmapSupported: DATA.filter(
                m => m.roadmapSupported
            ).length,
            legacyAISupported: DATA.filter(
                m => m.legacyAISupported
            ).length,
            totalSkills: DATA.reduce(
                (n, m) => n + m.skills.length, 0
            ),
            source: "V25_API_SNAPSHOT",
            readOnly: true
        };
    }

    window.EduPathProfileCatalogV25 = Object.freeze({
        getMajor,
        getMajors,
        getMajorId,
        getProgramCode,
        getSkills,
        isSupported,
        getStatus
    });

    console.info(
        "[EduPath Profile Catalog V25]",
        getStatus()
    );
})();
