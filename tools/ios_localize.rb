# 홈 화면 이름과 카메라·사진 권한 문구를 한국어(찍몬)·영어(Monstuff)로 나눈다.
require 'xcodeproj'
require 'fileutils'
proj = Xcodeproj::Project.open('ios/App/App.xcodeproj')
target = proj.targets.find { |t| t.name == 'App' }
group = proj.main_group.children.find { |g| g.respond_to?(:path) && g.path == 'App' } || proj.main_group
vg = group.new_variant_group('InfoPlist.strings')
texts = {
  'en' => { 'CFBundleDisplayName' => 'Monstuff', 'CFBundleName' => 'Monstuff',
            'NSCameraUsageDescription' => 'Take a photo of an object to wake up its monster.',
            'NSPhotoLibraryUsageDescription' => 'Choose a photo of an object to wake up its monster.' },
  'ko' => { 'CFBundleDisplayName' => '찍몬', 'CFBundleName' => '찍몬',
            'NSCameraUsageDescription' => '물건 사진을 찍어 몬스터를 깨우는 데 사용해요.',
            'NSPhotoLibraryUsageDescription' => '물건 사진을 골라 몬스터를 깨우는 데 사용해요.' }
}
texts.each do |lang, kv|
  dir = "ios/App/App/#{lang}.lproj"
  FileUtils.mkdir_p(dir)
  File.write("#{dir}/InfoPlist.strings", kv.map { |k, v| "\"#{k}\" = \"#{v}\";" }.join("\n") + "\n")
  ref = vg.new_reference("#{lang}.lproj/InfoPlist.strings")
  ref.name = lang
end
target.resources_build_phase.add_file_reference(vg, true)
proj.root_object.known_regions = (proj.root_object.known_regions + %w[en ko]).uniq
proj.save
puts "현지화 추가: #{texts.keys.join(', ')}"

# 개인정보 선언 파일(PrivacyInfo.xcprivacy)을 앱 번들에 넣는다. 없으면 업로드가 막힐 수 있음.
proj = Xcodeproj::Project.open('ios/App/App.xcodeproj')
target = proj.targets.find { |t| t.name == 'App' }
group = proj.main_group.children.find { |g| g.respond_to?(:path) && g.path == 'App' } || proj.main_group
FileUtils.cp('tools/native/PrivacyInfo.xcprivacy', 'ios/App/App/PrivacyInfo.xcprivacy')
unless group.files.any? { |f| f.path == 'PrivacyInfo.xcprivacy' }
  ref = group.new_reference('PrivacyInfo.xcprivacy')
  target.resources_build_phase.add_file_reference(ref, true)
end
proj.save
puts '개인정보 선언 파일 추가'
